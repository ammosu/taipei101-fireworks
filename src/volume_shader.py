"""OpenCL source for smoke.py. Kept inline so the Python project is self contained."""
SHADER = r"""
// Define the wind in one place for both the dense and the wispy component.
#ifdef CONTINUOUS_FILM
#define FLOW_VELOCITY (float3)(5.8f,11.f,2.9f)
#else
#define FLOW_VELOCITY (float3)(10.9f,2.f,2.9f)
#endif
// Camera parameters: eye/time, forward/focal length, right/near, up/slice spacing,
// minimum corner/bin width, volume extent/slice count.
kernel void voxelize(global const float4 *cam,
                     global const float4 *sources, global const int *ranges,
                     global const int *indices, write_only image3d_t fluid,
                     write_only image3d_t direction)
{
    int4 xyz = (int4)(get_global_id(0),get_global_id(1),get_global_id(2),0);
    float3 uv = (convert_float3(xyz.xyz)+.5f)/convert_float3(get_image_dim(fluid).xyz);
    float3 delta = uv*cam[5].xyz;
    float3 p = cam[4].xyz + delta;
    float tile = cam[4].w;
    int3 b = convert_int3(delta/tile);
    int3 count = convert_int3(cam[5].xyz/tile);
    int bin = (b.z*count.y+b.y)*count.x+b.x;
    float3 light = (float3)(.021f,.029f,.038f);
    float3 towards = 0;
    float weight = .031f;
    float length = 0;
    float fog = 0;
    for (int i = ranges[bin]; i < ranges[bin+1]; ++i) {
        int k = indices[i]*2;
        float4 center = sources[k];
        float3 d = center.xyz-p;
        float dd = dot(d,d);
        float u = dd*center.w;
        if (u >= 1.f) continue;
        float4 flux = sources[k+1];
        if (flux.w>0) {
            fog += flux.w * (native_exp(-4.205f*u)-.01492f);
        } else {
            float3 middle = p+d*.5f;
            // Occlusion by the main shaft, softened to approximate secondary scatter.
            float m = max(fabs(middle.x), fabs(middle.y));
            float block = mix(.09f,1.f,smoothstep(12.f,28.f,m));
            float w = (1.f-u);
            float3 deltaL = flux.xyz * (block*w*w/(19.f+dd));
            light += deltaL;
            float l = dot(deltaL,(float3)(.43f,.41f,.16f));
            towards += d*(l*native_rsqrt(dd+.01f));
            weight += l;
            length += l*native_sqrt(dd);
        }
    }
    write_imagef(fluid, xyz, (float4)(light,fog));
    write_imagef(direction,xyz,(float4)(towards,length)/weight);
}

const sampler_t WRAP = CLK_NORMALIZED_COORDS_TRUE | CLK_ADDRESS_REPEAT | CLK_FILTER_LINEAR;
const sampler_t FIELD = CLK_NORMALIZED_COORDS_TRUE | CLK_ADDRESS_CLAMP_TO_EDGE | CLK_FILTER_LINEAR;

inline float4 hash_noise(read_only image3d_t noise, float3 p) {
    return read_imagef(noise,WRAP,(float4)(p*(1.f/64),0));
}

inline float3 spin(float3 p) {
    return (float3)(.8f*p.x+.6f*p.y, -.48f*p.x+.64f*p.y-.6f*p.z, -.36f*p.x+.48f*p.y+.8f*p.z);
}

// Work in metres in a flowing coordinate system. Warp the input of each octave by
// larger eddies. The low-frequency terms move the billows, the rest erode them.
inline float4 medium(read_only image3d_t fluid, read_only image3d_t noise,
                     read_only image3d_t direction, float3 ray,
                     float3 p, float t, float3 low, float3 inv_size)
{
    float3 uvw = (p-low)*inv_size;
    float4 unwarped = read_imagef(fluid,FIELD,(float4)(uvw,0));
    float3 q = p-t*FLOW_VELOCITY;
    float4 a = hash_noise(noise,q*.079f);
    float4 b = hash_noise(noise,spin(q+a.xyz*2.6f)*.171f + t*.29f);
    float3 warp = a.xyz*5.4f + b.xyz*2.9f;
    float4 c = hash_noise(noise,spin(q+warp*.81f)*.384f - t*.21f);
    warp += c.xyz*1.46f;
    float4 advected = read_imagef(fluid,FIELD,(float4)(uvw + warp*inv_size,0));
    float density = advected.w*.87f + unwarped.w*.13f;
    if (density<.000011f) return 0.f;
    float4 d = hash_noise(noise,(q+warp*.61f)*.875f + t*.43f);
    float4 e = hash_noise(noise,spin(q+warp*.34f+d.xyz*.57f)*1.84f-t*.82f);
    float4 f = hash_noise(noise,(q+d.xyz*.3f+e.xyz*.19f)*4.27f+t*.54f);
    float value = a.w*.41f+b.w*.56f+c.w*.49f+d.w*.41f+e.w*.31f+f.w*.235f;
    float billow = clamp(.68f+value*3.16f,0.f,2.91f);
#ifdef CONTINUOUS_FILM
    float lee = smoothstep(-16.f,59.f,p.y);
    float opacity = .135f+.75f*lee+.37f*smoothstep(-4.f,56.f,-p.x);
#else
    float lee = smoothstep(-10.f,65.f,p.x);
    float opacity = .22f+.62f*lee;
#endif
    float3 border = fmin(uvw,1.f-uvw)/inv_size;
    float fade = smoothstep(0.f,23.f,fmin(fmin(border.x,border.y),border.z));
    float extinction = density*billow*billow * opacity*fade;
    float3 light = mix(unwarped.xyz,advected.xyz,.11f) * (.105f+.085f*lee);
    // The first angular moment of the illumination points toward the dominant
    // cluster. A short cone along this vector gives a soft shadow in the smoke.
    float4 moment = read_imagef(direction,FIELD,(float4)(uvw,0));
    float len = length(moment.xyz);
    float3 v = moment.xyz/fmax(len,.03f);
    float tau = 0;
    float span = fmin(moment.w,25.f);
    float3 adv = uvw+warp*inv_size;
    for (int j=0; j<5; j++) {
        float u = (j+.5f)*.2f;
        float3 a = mix(adv,uvw,u)+v*(u*u*span)*inv_size;
        tau += read_imagef(fluid,FIELD,(float4)(a,0)).w*u;
    }
    tau *= span*.4f*(.38f+.53f*lee);
    float visibility = native_exp(-tau);
    float ct = dot(ray,v);
    float h = 1.21f-.92f*ct;
    float phase = .7884f*native_rsqrt(h)/h;
    float direct = mix(1.f,phase,.71f*len);
    float scatter = .18f+.19f*native_sqrt(visibility)+(1.26f+.68f*lee)*direct*visibility;
#ifdef CONTINUOUS_FILM
    light *= scatter/(1.f+.238f*light.x);
#else
    light *= scatter;
#endif
    // In the shadows the dome contributes more than the incandescent spray.
    float indirect = 1.f/(1.f+dot(light,(float3)(1.63f,1.64f,.93f)));
    light = light * mix((float3)(1.f,.95f,.96f),(float3)(.77f,.89f,1.12f),indirect)
                  + (float3)(.002f,.005f,.011f)*indirect;
    return (float4)(light,extinction);
}

kernel void integrate(global const float4 *cam, global const float *depth,
                      read_only image3d_t fluid, read_only image3d_t noise, read_only image3d_t direction,
                      global float4 *result, global uchar *slices)
{
    int x = get_global_id(0), y = get_global_id(1);
    int w = get_global_size(0), h = get_global_size(1);
    int i = y*w+x;
    float3 eye = cam[0].xyz;
    float3 dir = cam[1].xyz + (cam[2].xyz*(x+.5f-w*.5f) + cam[3].xyz*(h*.5f-y-.5f))/cam[1].w;
    float to_z = native_rsqrt(dot(dir,dir));
    dir *= to_z;
    float3 low = cam[4].xyz;
    float3 size = cam[5].xyz;
    float3 near3 = (low-eye)/dir, far3 = (low+size-eye)/dir;
    float3 a = fmin(near3,far3), b = fmax(near3,far3);
    float start = fmax(0.f, fmax(a.x,fmax(a.y,a.z)));
    float stop = fmin(depth[i]/to_z, fmin(b.x,fmin(b.y,b.z)));
    float3 radiance = 0;
    float trans = 1;
#ifdef CONTINUOUS_FILM
    const float step_m = .415f;
#else
    float step_m = cam[2].w>100.f ? .61f : .355f;
#endif
    float whole;
    float seed = fract(x*.06711056f+y*.00583715f,&whole);
    float jitter = fract(52.982f*seed,&whole);
    int is_deep = ((x|y)&1)==0;
    int stride = ((w+1)/2)*((h+1)/2);
    int deep = (y/2)*((w+1)/2)+(x/2);
    int layer = 0, layers = (int)cam[5].w;
    float zbase = cam[2].w;
    float dz = cam[3].w;
    for(float s=start+step_m*jitter; s<stop && trans>.002f; s+=step_m) {
        if (is_deep) {
            while(layer < layers && zbase+layer*dz < s*to_z) {
                slices[deep+layer*stride] = convert_uchar_sat_rte(trans*255);
                ++layer;
            }
        }
        float3 p = eye+dir*s;
        float4 m = medium(fluid,noise,direction,dir,p,cam[0].w,low,1.f/size);
        float opacity = 1.f-native_exp(-m.w*step_m);
        radiance += m.xyz*(trans*opacity);
        trans *= 1.f-opacity;
    }
    if (is_deep) {
        for (; layer<layers; ++layer)
            slices[deep+layer*stride] = convert_uchar_sat_rte(trans*255);
    }
    result[i] = (float4)(radiance,trans);
}
"""


SHADER += r"""
// Analytic line integral through small gaussian smoke puffs. The smooth
// envelope is modulated at the ray's closest approach by the advected flow.
kernel void weave(global const float4 *cam, global const float *depth,
                  read_only image3d_t fluid, read_only image3d_t noise,
                  global float4 *result, global const uchar *slices,
                  global const float4 *dust, global const int *offsets,
                  global const int *ids)
{
    int x=get_global_id(0), y=get_global_id(1);
    int w=get_global_size(0), h=get_global_size(1);
    int tile=(y/16)*((w+15)/16)+x/16;
    int id=y*w+x;
    float3 eye = cam[0].xyz;
    float t = cam[0].w;
    float3 dir = cam[1].xyz + (cam[2].xyz*(x+.5f-w*.5f) + cam[3].xyz*(h*.5f-y-.5f))/cam[1].w;
    float to_z = native_rsqrt(dot(dir,dir));
    dir *= to_z;
    int stride=((w+1)/2)*((h+1)/2);
    int pixel=(y/2)*((w+1)/2)+(x/2);
    float3 light=0;
    float optical=0;
    for(int j=offsets[tile]; j<offsets[tile+1]; ++j) {
        int k=2*ids[j];
        float4 source=dust[k];
        float4 meta=dust[k+1];
        float3 v=source.xyz-eye;
        float s=dot(dir,v);
        float z=s*to_z;
#ifdef CONTINUOUS_FILM
        float span = 2.78f*source.w;
        if (s < -span || z > depth[id]+span) continue;
#else
        if (z>depth[id] || z<1.f) continue;
#endif
        float3 d=dir*s-v;
        float d2=dot(d,d);
        float radius=source.w;
#ifdef CONTINUOUS_FILM
        if(d2>11.4f*radius*radius) continue;
#else
        if(d2>7.7f*radius*radius) continue;
#endif

        // Fraction of a Gaussian along this ray between the lens and
        // the first surface. A crossing no longer deletes a whole puff.
        float chord=1.f;
#ifdef CONTINUOUS_FILM
        if (s<span || z>depth[id]-span) {
            float k=1.11355f/radius;
            float last=depth[id]/to_z;
            chord=.5f*(erf(s*k)+erf((last-s)*k));
            s=clamp(s,0.f,last);
            z=s*to_z;
        }
#endif
        float3 point=eye+dir*s;
        float3 q=point-t*FLOW_VELOCITY;
        float4 n=hash_noise(noise,q*2.9f);
        float4 m=hash_noise(noise,spin(q+n.xyz*.13f)*6.5f);
        float a=hash_noise(noise,spin(q+m.xyz*.073f)*14.46f).w;
        float3 u=d/radius+n.xyz*.89f+m.xyz*.38f;
        float billow=clamp(.77f+1.18f*n.w+.91f*m.w+.63f*a,0.f,2.2f);
        float aa=s/(cam[1].w*radius);
        float spread=1.f+.16f*aa*aa;
#ifdef CONTINUOUS_FILM
        // Match the covariance of a Gaussian convolved with a uniform
        // camera shutter. Only the component along the motion broadens.
        float3 motion=meta.yzw;
        float inv=1.f/spread;
        float elongation=1.f+(.206667f*inv)*dot(motion,motion);
        float axial=dot(u,motion);
        float r2=dot(u,u)-.206667f*inv*axial*axial/elongation;
        float profile=native_exp(-1.24f*r2*inv)*inv*native_rsqrt(elongation);
#else
        float profile=native_exp(-1.24f*dot(u,u)/spread)/spread;
#endif
        float tau=meta.x*profile*billow*.34f*chord;
        float f=clamp((z-cam[2].w)/cam[3].w,0.f,cam[5].w-1.001f);
        int L=(int)f;
        float tr=mix((float)slices[L*stride+pixel],(float)slices[(L+1)*stride+pixel],f-L)/255.f;
        float3 uvw=(point-cam[4].xyz)/cam[5].xyz;
        float3 direct=read_imagef(fluid,FIELD,(float4)(uvw,0)).xyz;
        float3 shade=(float3)(.092f,.118f,.163f)+.56f*direct/(1.f+.19f*direct);
        light += shade*(tr*tau);
        optical += tr*tau;
    }
    float opacity = 1.f-native_exp(-optical);
    result[id]=result[id]*(1.f-opacity)+(float4)(light*(opacity/fmax(.000001f,optical)),0.f);
}
"""

# Bake the same medium into a compact 3-D texture for the editable scene.
# RGB is local in-scattering per metre, alpha is extinction per metre.
# The phase term is evaluated for the assigned camera at capture time.
SHADER += r"""
kernel void snapshot(global const float4 *cam, read_only image3d_t fluid,
                     read_only image3d_t noise, read_only image3d_t direction,
                     global float4 *voxel) {
    int x=get_global_id(0),y=get_global_id(1),z=get_global_id(2);
    int nx=get_global_size(0),ny=get_global_size(1),nz=get_global_size(2);
    float3 uvw=((float3)(x,y,z)+.5f)/(float3)(nx,ny,nz);
    float3 p=cam[4].xyz+uvw*cam[5].xyz;
    float3 ray=normalize(p-cam[0].xyz);
    float4 m=medium(fluid,noise,direction,ray,p,cam[0].w,cam[4].xyz,1.f/cam[5].xyz);
    voxel[(z*ny+y)*nx+x]=m.w>.00005f ? (float4)(m.xyz*m.w,m.w) : (float4)(0.f);
}
"""

# The geometric normal and first-hit depth reconstruct the origin of a
# secondary ray into exactly the same smoke as the primary camera sees.
# Use the vertical glass of the modules only. A soft gate suppresses
# multi-surface normals at railing edges and louvre lines.
SHADER += r"""
kernel void reflected_clouds(global const float4 *cam, global const float *depth,
                             global const float *normal, read_only image3d_t fluid,
                             read_only image3d_t noise, read_only image3d_t direction,
                             global float4 *result) {
    int x=get_global_id(0), y=get_global_id(1);
    int w=get_global_size(0), h=get_global_size(1), i=y*w+x;
    result[i]=0.f;
    float3 dir = cam[1].xyz + (cam[2].xyz*(x+.5f-w*.5f)
                              +cam[3].xyz*(h*.5f-y-.5f))/cam[1].w;
    float3 p = cam[0].xyz + dir*depth[i];
    float r = fmax(fabs(p.x),fabs(p.y));
    if (p.z<117.6f || p.z>386.4f || r>27.f || r<21.f) return;
    float3 n = vload3(i,normal);
    float len = length(n);
    if (len < .67f) return;
    n /= len;
    float3 axis = fabs(p.x)>fabs(p.y) ? (float3)(sign(p.x),0.f,0.f)
                                     : (float3)(0.f,sign(p.y),0.f);
    float align = smoothstep(.92f,.995f,dot(n,axis))*smoothstep(.67f,.999f,len);
    if (align < .01f) return;
    dir=normalize(dir);
    float facing = -dot(n,dir);
    float3 refl = dir + n*(2.f*facing);
    if (dot(refl,axis)<.07f) return;
    float3 radiance=0.f;
    float trans=1.f;
    // Fast close march followed by longer steps into the softer old cloud.
    float whole;
    float jitter = fract(52.982f*fract(x*.06711f+y*.00584f,&whole),&whole);
    float3 low=cam[4].xyz;
    float3 inv_size=1.f/cam[5].xyz;
    for (float d=.32f; d<137.f && trans>.015f;) {
        float step_m=.41f+d*.014f;
        float3 q=p+refl*(d+step_m*jitter);
        float4 m=medium(fluid,noise,direction,refl,q,cam[0].w,low,inv_size);
        float opacity=1.f-native_exp(-m.w*step_m);
        radiance+=m.xyz*(trans*opacity);
        trans*=1.f-opacity;
        d+=step_m;
    }
    float f=1.f-clamp(facing,0.f,1.f);
    float coat=.18f+.56f*f*f*f*f*f;
    result[i]=(float4)(radiance*coat*(float3)(.73f,.98f,1.f),.23f*(1.f-trans))*align;
}
"""
