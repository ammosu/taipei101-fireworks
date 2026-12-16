"""OpenCL close-up renderer for pellet.py, in units of pellet radius."""

SHADER = r"""
// LOOK 0 is the original cracked ember. 1-3 are white-hot comet heads:
// 1 keeps molten texture, 2 is brighter and smoother, 3 is nearly blown out.
#ifndef LOOK
#define LOOK 2
#endif
#if LOOK==1
#define ROUGH .55f
#define WHITE 2.1f
#define DETAIL 1.05f
#define HALO .42f
#define SIZE .84f
#elif LOOK==2
#define ROUGH .50f
#define WHITE 3.9f
#define DETAIL .85f
#define HALO .85f
#define SIZE .76f
#else
#define ROUGH .46f
#define WHITE 8.5f
#define DETAIL .72f
#define HALO 1.45f
#define SIZE .66f
#endif
constant sampler_t REPEAT_LINEAR = CLK_NORMALIZED_COORDS_TRUE |
                                  CLK_ADDRESS_REPEAT | CLK_FILTER_LINEAR;

static inline float4 n4(read_only image3d_t tex, float3 p) {
    return read_imagef(tex,REPEAT_LINEAR,(float4)(p*(1.f/64.f),0.f));
}

static inline float3 spin(float3 a) {
    return (float3)(.8f*a.x+.6f*a.z, .48f*a.x+.60f*a.y-.64f*a.z,
                     -.36f*a.x+.8f*a.y+.48f*a.z);
}

static inline float3 solid_space(float3 p, float t) {
    // A slow tumble, evaluated on the show clock, not per rendered frame.
    float a = t*.088f;
    return (float3)(p.x*cos(a)-p.y*sin(a),p.y*cos(a)+p.x*sin(a),p.z);
}

// Rough signed distance near a chipped, slightly flattened lump. The coarse
// notches displace the silhouette. Fine pores live only in the shading layer.
static inline float field(read_only image3d_t tex, float3 p) {
    float3 q = p*(float3)(.976f,1.069f,1.003f);
    float4 a = n4(tex,q*1.9f);
    float4 b = n4(tex,spin(q)*4.9f+a.xyz*.57f);
    float4 c = n4(tex,spin(spin(q))*13.4f+b.xyz*.73f);
    float4 d = n4(tex,q*31.f+c.xyz*.62f);
#if LOOK
    // Burning evenly: rounded in front and drawn out behind.
    q.x *= p.x<0.f ? .56f : 1.02f;
    float r = length(q)+ROUGH*(.229f*a.x+.099f*b.y+.054f*c.z+.021f*d.w);
    return r - SIZE;
#else
    float r = length(q)+.229f*a.x+.099f*b.y+.054f*c.z+.021f*d.w;
    return r - 1.f + .092f*fmax(0.f, .45f-p.x);
#endif
}

static inline float3 gradient(read_only image3d_t tex, float3 p, float eps) {
    float2 h = (float2)(eps,-eps);
    return normalize(h.xyy*field(tex,p+h.xyy)+h.yyx*field(tex,p+h.yyx)
                  + h.yxy*field(tex,p+h.yxy)+h.xxx*field(tex,p+h.xxx));
}

// Warped 3-D cellular fractures. The gap between the two nearest sites
// approximates distance to an edge and remains attached to the turning lump.
static inline float2 fracture(read_only image3d_t tex, float3 p) {
    float3 cell = floor(p);
    float a=4.f, b=4.f, region=0.f;
    for(int i=-1; i<=1; ++i)
    for(int j=-1; j<=1; ++j)
    for(int k=-1; k<=1; ++k) {
        float3 c = cell+(float3)(i,j,k)+.5f;
        float4 noise = n4(tex,c);
        float3 d = c+.46f*noise.xyz-p;
        float dsq = dot(d,d);
        b = fmin(b,fmax(a,dsq));
        region = dsq<a ? noise.w : region;
        a = fmin(a,dsq);
    }
    return (float2)(sqrt(b)-sqrt(a),region);
}

static inline float3 surface(read_only image3d_t tex, float3 p, float3 view,
                      float t, float footprint) {
    float3 n = gradient(tex,p,clamp(footprint*.48f,.003f,.025f));
    float rim = 1.f-clamp(-dot(n,view),0.f,1.f);
    float4 a = n4(tex,p*2.45f+4.1f);
    float3 q = spin(p+a.xyz*.136f);
    float4 b = n4(tex,q*6.5f);
    float4 c = n4(tex,q*18.8f+b.xyz*.76f);
    float4 d = n4(tex,q*48.2f+c.xyz*.86f);
    float4 e = n4(tex,q*126.f+d.xyz*1.2f);
    float4 grain = n4(tex,p*258.f+2.f*c.xyz);
    float2 plate = fracture(tex,q*3.7f+b.xyz*.22f+c.xyz*.11f+d.xyz*.034f);
    float fissure = 1.f-smoothstep(.001f,.065f,plate.x+.045f*d.y);
    float blister = .45f*a.y+.61f*b.w+.55f*c.x+.37f*d.z+.18f*e.y;
    float crust = .08f+.56f*plate.y+.62f*a.w+.42f*b.y+.34f*c.w+.28f*d.x+.21f*e.w;
    float fire = .61f+blister*.38f-.32f*crust-.152f*p.x+.135f*fissure;
    fire += .155f*grain.x+.041f*sin(t*1.03f+blister*4.9f);
    float pores = smoothstep(.0f,.37f,crust-.47f*blister);
    float charred = pores*(1.f-fissure)*(.83f+.20f*e.z);
    float heatflow = clamp(1.65f-1.67f*length(p)+.068f*e.w,-.5f,.54f);
    // Amber-red embers, then fresh exposed incandescent material.
    float heat = clamp((fire+heatflow)*(1.f-.81f*charred)+.23f*fissure,0.f,1.34f);
    float3 radiance = (float3)(5.8f*heat*heat,2.36f*pow(heat,3.45f),.96f*pow(heat,5.5f));
#if LOOK
    // Boiling metal: convective cells, with thin cooler skins adrift on them.
    float cell = smoothstep(.0f,.34f,plate.x+.05f*d.y);
    float boil = .56f*b.w+.44f*c.x+.36f*d.z+.24f*e.y;
    float skin = smoothstep(.12f,.62f,a.w*.8f+.6f*c.w+.35f*d.x+.2f*e.w);
    float temp = 1.f+DETAIL*(.30f*boil+.17f*(cell-.6f)-.50f*skin);
    temp -= .50f*pow(rim,1.7f)+.06f*clamp(p.x,0.f,1.f);
    temp = clamp(temp,.30f,1.35f);
    return WHITE*(float3)(pow(temp,2.1f),.80f*pow(temp,3.1f),.50f*pow(temp,4.7f));
#endif
    float reflection = clamp(.38f-.48f*n.x+.18f*n.z+.21f*e.z,.04f,.95f);
    float ash = (.044f+.19f*rim*rim+.047f*grain.z)*reflection;
    return radiance + ash*(float3)(1.f,.34f,.12f);
}

static inline float4 hit(read_only image3d_t tex, float3 eye, float3 ray,
                  float ms, float f) {
    float z = -dot(eye,ray);
    float3 center = eye+z*ray;
    float disc = 1.88f-dot(center,center);
    if (disc<=0.f || z<-.5f) return 0.f;
    float r = sqrt(disc);
    float s = fmax(.001f,z-r);
    float3 dir = solid_space(ray,ms);
    float3 org = solid_space(eye,ms);
    for (int i=0; i<105 && s<z+r; ++i) {
        float3 p = org+dir*s;
        float d = field(tex,p);
        if (d<.00085f) {
            return (float4)(surface(tex,p,dir,ms,s/f),s);
        }
        s += fmax(.0014f,.49f*d);
    }
    return 0.f;
}

// The same moving frame contains the burning surface and a wake of hot gas.
// Nested eddies wrinkle a thin luminous reaction sheet. The cooler, wider
// envelope of the wake receives light from the core and attenuates the city.
static inline float4 medium(read_only image3d_t tex, float3 p, float ms, float radiant) {
    float d = fmax(0.f,-p.x);
    float rr = length(p.yz);
    if (rr>2.4f+.57f*d) return 0.f;
    float u = p.x+ms*1.49f;
    // Narrow sprays of hot fines occupy the centre of the wake. These meet
    // the dispersed gold trail at 20-60 cm, replacing the unresolved line
    // with separate filaments before the camera can resolve the surface.
    float3 coreline=0.f;
    if (d>.21f && rr<1.73f && radiant>.0001f) {
        float4 a = n4(tex,(float3)(u*.64f,4.7f,2.19f));
        float4 b = n4(tex,(float3)(u*2.2f,p.y*5.7f,p.z*5.7f));
        float4 c = n4(tex,(float3)(u*5.73f,p.y*14.5f,p.z*14.5f));
        float4 fleck = n4(tex,(float3)(u*1.23f,2.5f,9.5f));
        float4 bead = n4(tex,(float3)(u*3.22f,10.5f,1.5f));
        float mix = smoothstep(2.6f,9.3f,d);
        float pulse = .67f*fleck.x+.53f*bead.z+.22f*a.x;
        float hot = smoothstep(-.29f,.43f,pulse);
        float2 radial = p.yz+(.081f+.012f*d)*a.yz+.062f*b.yz;
        radial += mix*.057f*fleck.yz;
        float r2 = dot(radial,radial);
        float scatter = .034f*(1.f-mix*(.85f-.43f*hot));
        float knots = clamp(.76f+.63f*a.x+.51f*b.w+.61f*c.z,.018f,1.9f);
        float fine = native_exp(-r2/scatter)+.023f*native_exp(-.14f*r2/scatter);
        float falloff = smoothstep(.23f,1.2f,d)*(1.f-smoothstep(11.f,36.f,d));
        // Several narrow, cooling streams drift apart in the slipstream.
        // A common variation along each 3-D filament keeps the breaks in
        // the very same locations from one viewpoint to the next.
        float2 side = radial + (.27f+.011f*d)*fleck.zy;
        float trace = native_exp(-dot(side,side)/.009f)*smoothstep(.15f,.69f,bead.x);
        float pieces = 1.f+mix*(.012f+2.07f*hot*hot-1.f);
        float energy = fine*pieces+trace*mix*1.29f;
        float warm = 1.f - .39f*mix*(1.f-hot);
        coreline = (float3)(1.f,.46f*warm,.114f*warm*warm)*knots*energy*falloff*radiant;
    }
    if (d>=16.f) return (float4)(coreline,0.f);
    float3 w = (float3)(u*.32f,p.y,p.z);
    float4 a = n4(tex,w*.93f+2.f);
    float4 b = n4(tex,spin(w)*1.79f+a.xyz*.67f+ms*.12f);
    float4 c = n4(tex,spin(spin(w))*4.15f+a.xyz*1.13f+b.xyz*.83f);
    float4 g = n4(tex,w*9.76f+b.xyz*1.64f+c.xyz*1.01f);
    float4 h = n4(tex,w*22.35f+c.xyz*1.91f+g.xyz*.98f);
    float swell = (1.f-smoothstep(-2.3f,.60f,p.x));
    float wake = 1.f-smoothstep(9.f,16.f,d);
    float2 curl = (a.yz*.58f+b.xz*.29f+c.xy*.13f+g.xy*.063f);
    float2 side = p.yz+curl*(.35f+swell*(.78f+d*.2f));
    side.y -= .016f*d*d;
    float radius = length((float3)(fmax(0.f,p.x),side));
    float eddy = .58f*a.w+.38f*b.w+.28f*c.w+.172f*g.w+.116f*h.w;
    float field = radius-(.91f+.029f*d)+eddy*(.173f+.39f*swell);
    float gas = 1.f-smoothstep(.027f,.26f,fabs(field));
    float sheet = 1.f-smoothstep(.005f,.081f,fabs(field+.054f*c.y));
    float heat = .81f-.146f*d+.57f*eddy+.43f*b.y+.24f*c.z+.12f*g.z;
    float fire = smoothstep(.24f,.73f,heat);
    float3 streak = (float3)(u*.21f,side);
    float4 threads = n4(tex,streak*5.2f+c.xyz*.35f+g.xyz*.21f);
    float4 striae = n4(tex,streak*17.3f+threads.xyz*.63f);
    float embers = smoothstep(.36f,.85f,threads.z+.34f*striae.x);
    float skirt = smoothstep(1.45f,1.76f,1.81f-fabs(field-.23f-.11f*threads.y-.14f*g.x));
    float lace = embers*skirt*smoothstep(.086f,.31f,heat-.093f*d);
    float roll = (1.f-smoothstep(-.51f,1.13f,p.x));
    roll *= 1.f-smoothstep(.91f,1.28f,length((float3)(fmax(p.x,0.f),p.yz))-.51f*d);
    float burn = ((.14f*gas+1.72f*sheet)*fire+2.9f*lace)*roll;
    float core = 1.f-smoothstep(.62f,2.56f,radius+.79f*d);
    float3 emission = (float3)(3.2f*burn, 1.1f*burn*fire, .19f*burn*fire*fire);
    emission+=burn*(float3)(1.6f,2.3f,1.83f)*core;
    // Hot threadlike ejecta tear out of the laminar boundary layer. Tracing
    // their cross-section through the eddies keeps the curls in world space.
    float shear = clamp(.9f-p.x,0.f,4.6f);
    float2 drift = curl*(.111f+.073f*shear);
    float ang = atan2(p.z+drift.y,p.y+drift.x);
    float bend = .08f*sin(u*4.1f+ang*3.f)+.05f*cos(u*6.7f-.38f*ms);
    float route = ang+.057f*shear*b.z+bend;
    float arc = cos(route*11.f+2.7f*sin(ang*3.f));
    float guard = length((float3)(fmax(p.x,0.f),p.yz+drift));
    float gap = guard-(1.01f+.057f*c.w+.016f*h.y+.083f*shear);
    gap += .29f*swell*sin(ang*4.f+u*2.54f);
    float curtain = 1.f-smoothstep(.006f,.042f+.011f*shear,fabs(gap));
    float thread = curtain*smoothstep(.29f,.99f,arc+.29f*g.y);
    float jet = thread*(1.f-smoothstep(.48f,4.4f,shear));
    jet *= .26f+.74f*smoothstep(-.43f,.39f,a.y+.41f*b.w);
    emission += (float3)(4.54f,1.39f,.254f)*jet;
#if LOOK
    // Long golden filaments, straight in the slipstream, replace the flames.
    float3 lane = (float3)(u*.085f,p.y,p.z);
    float spread = 1.f/(1.f+.16f*d);
    float2 fan = p.yz*spread+.045f*b.yz+.02f*d*a.yz*spread;
    float4 fa = n4(tex,(float3)(u*.10f,fan*4.6f));
    float4 fb = n4(tex,(float3)(u*.22f+7.f,fan*11.5f));
    float4 fc = n4(tex,(float3)(u*1.35f,fan*19.f));
    float fibre = smoothstep(.22f,.80f,.62f*fa.x+.60f*fb.y+.16f*fc.z);
    float fine2 = smoothstep(.34f,.92f,.7f*fb.w+.5f*fc.x);
    float body2 = native_exp(-1.9f*dot(fan,fan))*smoothstep(.02f,1.05f,d);
    float cool = native_exp(-.20f*d);
    float strength = body2*(2.1f*fibre+1.7f*fine2+.045f)*(.22f+.78f*cool);
    float3 gold = mix((float3)(1.f,.40f,.085f),(float3)(1.f,.78f,.46f),native_exp(-.42f*d));
    emission = .30f*emission*(float3)(1.f,1.25f,1.5f)+gold*strength*(2.0f+(1.2f+.22f*WHITE)*native_exp(-.75f*d));
#endif
    // The thin outer skin is smoky and almost transparent. Its brightest
    // edges are backlit by the sheet rather than by an ambient orange wash.
    float billow = (field-.61f-.07f*d+eddy*.62f)/(1.f+.28f*d);
    float soot = (1.f-smoothstep(.02f,.47f,fabs(billow)))*
                 smoothstep(-.53f,.72f,a.x+.76f*b.w+.61f*c.y+.43f*g.z+.31f*h.w);
    float fringe = 1.f-smoothstep(.005f,.089f,fabs(billow-.31f-.13f*b.x));
    float density = (.54f*soot+1.33f*fringe*soot)*(1.f-smoothstep(-1.4f,.74f,p.x))+.078f*burn;
    float3 light = (float3)(.02f,.017f,.015f)+(float3)(.92f,.44f,.26f)*
                   (3.f/(2.8f+dot(p,p))+.33f*fire);
    density *= 1.f-.78f*smoothstep(2.8f,11.f,d);
    light += (float3)(.172f,.068f,.018f)*smoothstep(1.7f,8.f,d);
    return (float4)(emission+light*density,density)*wake+(float4)(coreline,0.f);
}

static inline float4 plume(read_only image3d_t tex, float3 eye, float3 ray, float time,
                    float stop, float jitter, float f) {
    float3 near3 = ((float3)(-36.f,-7.f,-7.f)-eye)/ray;
    float3 far3  = ((float3)(2.38f,7.f,7.f)-eye)/ray;
    float3 a=fmin(near3,far3), b=fmax(near3,far3);
    float s = fmax(0.f,fmax(a.x,fmax(a.y,a.z)));
    float end = fmin(stop,fmin(b.x,fmin(b.y,b.z)));
    float3 radiance = 0.f;
    float trans = 1.f;
    float distance = length(eye)*.017f;
    float radiant = 143.f*pow(clamp((distance-.19f)/5.13f,0.f,1.f),1.43f);
    while (s+.00005f<end) {
        float3 p = eye+ray*s;
        float span = fmax(.0f,-p.x-1.7f);
        float ds = fmin(end-s,clamp(.018f+.0073f*span+.091f*s/f,.018f,.27f));
        float4 m = medium(tex,p+ray*(ds*jitter),time,radiant);
        float tau = m.w*ds;
        radiance += trans*ds*m.xyz*(1.f-.5f*tau);
        trans *= native_exp(-tau);
        s += ds;
    }
    return (float4)(radiance,trans);
}

kernel void pellet(global const float4 *cam, read_only image3d_t texture,
                   global const float4 *dust, global const int *offsets,
                   global const int *indices, global const float *src,
                   global float *dst) {
    int x=get_global_id(0),y=get_global_id(1);
    int w=get_global_size(0),h=get_global_size(1);
    int i=w*y+x;
    float2 xy = (float2)(x+.5f,y+.5f);
    float integral=0.f;
    float seed=fract(x*.06711056f+y*.00583715f,&integral);
    float jitter=fract(seed*52.982f+cam[8].x*.618033f,&integral);
    float sub=(jitter-.5f)*.96f;
    float4 origin = cam[0]+sub*cam[4];
    float4 forward = cam[1]+sub*cam[5];
    float4 right = cam[2]+sub*cam[6];
    float4 up = cam[3]+sub*cam[7];
    float3 eye=origin.xyz;
    float ms=origin.w,f=forward.w,focus=right.w;
    float3 r=right.xyz,u=up.xyz;
    float3 v=forward.xyz+(r*(xy.x-w*.5f)+u*(h*.5f-xy.y))/f;
    float3 ray=normalize(v);
    float3 bg=vload3(i,src);
    float3 base=0.f;
    float covered=0.f,z=0.f;
    float along = -dot(eye,ray);
    float3 perp = eye+ray*along;
    if (along>0.f && dot(perp,perp)<2.35f) {
        // A fixed spiral on the physical lens integrates the displaced crust.
        // Every ray converges at the chosen focal plane, very slightly inside
        // the front hemisphere. Peripheral spall softens before the hot cracks.
        float2 d=(float2)(-.375f,.125f);
        int samples = (int)cam[8].w;
        for(int j=0;j<samples;++j) {
            float index = j*cam[8].y+cam[8].x;
            float angle = index*2.399963f;
            float3 aperture = (r*cos(angle)+u*sin(angle))*(.148f*sqrt((index+.5f)/(samples*cam[8].y)));
            // The sharp edges of the glowing cracks require more shutter
            // samples than the smooth gas. Offset each lens ray in time.
            float time_delta=(j+.5f+.18f*sub)/samples-.5f-sub;
            float4 moved=origin+cam[4]*time_delta;
            float3 drift = cam[5].xyz+
                           (cam[6].xyz*(xy.x-w*.5f)+cam[7].xyz*(h*.5f-xy.y))/f
                           -(v-forward.xyz)*(cam[5].w/f);
            float3 dir = normalize(v+drift*time_delta+(r*d.x+u*d.y)/f-aperture/focus);
            float4 body = hit(texture,moved.xyz+aperture,dir,moved.w,f);
            if(body.w>0.f) {
                base+=body.xyz;
                covered+=1.f;
                z+=body.w;
            }
            d=(float2)(d.y,-d.x);
        }
        base/=samples;
        covered/=samples;
        z/=samples;
    }
    float limit = covered>.0f?z/covered:1.e6f;
    float zpellet = limit*dot(ray,forward.xyz);
    float4 vol = plume(texture,eye,ray,ms,limit,jitter,f);
    float3 rgb=vol.xyz+vol.w*(base+bg*(1.f-covered));
    // Exposure budget of unresolved hot inclusions. Spread over a
    // finite angular radius rather than allowing a single hot pixel to pop
    // out as the lens resolves the incandescent, self-shadowed surface.
    if (along>0.f && dot(perp,perp)<19.f) {
        float radius=f/along;
        float sigma2=.39f+.168f*radius*radius;
        float q=dot(perp,perp)*radius*radius/sigma2;
        float energy=6100.f*(w*(1.f/960.f))*(w*(1.f/960.f));
        float d=along*.017f;
        float strength=smoothstep(.159f,.46f,d)*(d*d/(d*d+.53f));
        float glare=energy*strength/(6.283185f*sigma2);
        float spread=.945f*native_exp(-.5f*q)+.007f*native_exp(-.054f*q);
        rgb+=(float3)(1.f,.608f,.277f)*glare*spread;
    }
#if LOOK
    // Veiling glare around a source far brighter than the rest of the frame.
    if (along>0.f) {
        float out2=fmax(0.f,native_sqrt(dot(perp,perp))-SIZE*.86f);
        float close2=1.f-smoothstep(1.5f,4.2f,along*.017f);
        rgb+=HALO*close2*(1.f-.35f*covered)*((float3)(1.f,.74f,.42f)*.95f*native_exp(-4.2f*out2)
             +(float3)(1.f,.60f,.26f)*.17f*native_exp(-1.15f*out2));
    }
#endif
    int tile = (y/16)*((w+15)/16)+x/16;
    for(int j=offsets[tile];j<offsets[tile+1];++j) {
        int k=indices[j]*5;
        float4 pos=dust[k], hot=dust[k+1];
        float2 delta=xy-pos.xy;
        float4 jet=dust[k+2], light=dust[k+3];
        float radius=sqrt(.18f+pos.w*pos.w+hot.w*hot.w);
        float2 shift=dust[k+4].xy;
        float stride=length(shift);
        float smear=smoothstep(.19f*radius,1.13f*radius,stride);
        float2 axis=shift/fmax(stride,.0001f);
        float along=dot(delta,axis);
        float2 normal=delta-axis*along;
        delta -= axis*clamp(along,-.5f*stride,.5f*stride)*smear;
        float shutter = radius/(radius+.63662f*stride*smear);
        float axial = dot(delta,jet.xy);
        float lateral = delta.y*jet.x-delta.x*jet.y;
        float width=.66f+.17f*radius;
        float defocus=pos.w/radius;
        float elongate = defocus*(.12f+.63f*jet.w);
        float2 uv=(float2)(axial/(1.f+elongate),lateral)/radius;
        float d = length(uv);
        float visible = shutter*(pos.z>zpellet ? 1.f-covered : 1.f);
        if (visible<.001f) continue;
        float wake = axial/fmax(.1f,pos.w*jet.z);
        if (wake>0.f && wake<1.f) {
            float sigma = .44f+.66f*hot.w+.41f*pos.w*(1.f-wake);
            float kink = jet.w*6.28f+wake*7.73f;
            float offset = (lateral+.34f*pos.w*sin(kink)*wake)/sigma;
            float plume = .21f*pow(1.f-wake,1.76f)*native_exp(-offset*offset);
            plume *= clamp(.52f*pos.w/sigma,0.f,1.f);
            rgb += hot.xyz*(float3)(1.f,.74f,.41f)*plume*visible;
        }
        if (d>1.5f+1.21f/radius) continue;
        float4 chip=n4(texture,(float3)(uv*2.f,jet.w*53.7f));
        float edge=radius*(1.f+defocus*(chip.x*.206f+chip.y*.17f));
        float mask=1.f-smoothstep(edge-width,edge+width,d*radius);
        float alpha=mask*defocus*defocus*visible;
        float3 n=normalize((float3)(-sqrt(fmax(.001f,1.f-d*d)),delta.x/radius,-delta.y/radius));
        float incident=clamp(dot(n,light.xyz),0.f,1.f);
        float bright = smoothstep(.22f,.89f,incident+.24f*chip.w);
        float3 c=hot.xyz*(.56f+.34f*incident+.44f*chip.z+.24f*d*d);
        c+=light.w*(float3)(14.1f,8.6f,3.1f)*(bright+.07f);
        if (smear>.0f) {
            // Analytic integral of each small blurred disk along the sensor
            // motion. Consecutive shutter subintervals meet without beads.
            float pad=.18f+.74f*radius;
            float chord=sqrt(fmax(0.f,radius*radius+.23f-dot(normal,normal)));
            float len=clamp((fmin(.5f*stride,along+chord)-
                            fmax(-.5f*stride,along-chord))/stride,0.f,1.f);
            float coverage=len*(1.f-smoothstep(pad,1.19f*radius+.23f,length(normal)));
            float front = pos.z>zpellet ? 1.f-covered : 1.f;
            alpha=mix(alpha,coverage*front*defocus*defocus,smear);
            c=mix(c,hot.xyz*.92f+light.w*(float3)(2.14f,.93f,.42f),smear);
        }
        rgb=mix(rgb,c,alpha)+.37f*alpha*rgb;
    }
    float3 sample = mix(bg,rgb,up.w)*cam[8].z;
    if (cam[8].x>.5f) sample += vload3(i,dst);
    vstore3(sample,i,dst);
}
"""
