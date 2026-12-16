"""The low cloud deck illuminated by the aggregate light of the show.

The compact voxel lattice resolves turbulent plumes around the decks. Its
world-space continuation through a much larger cloud is evaluated explicitly
along the same primary rays, so a roof in front cuts a silhouette in the fog.
"""
from functools import lru_cache
from math import exp, expm1

import numpy as np
from film_sparks import events

WEATHER = r"""
kernel void haze_deck(global const float4 *cam, global const float *depth,
                      read_only image3d_t noise, global const float4 *lamps,
                      global float4 *rays, global uchar *deep) {
    int x=get_global_id(0), y=get_global_id(1);
    int w=get_global_size(0), h=get_global_size(1);
    int i=w*y+x;
    float4 main=rays[i];
    float3 eye=cam[0].xyz;
    float3 v=cam[1].xyz+(cam[2].xyz*(x+.5f-w*.5f)+cam[3].xyz*(h*.5f-y-.5f))/cam[1].w;
    float zscale=length(v);
    float3 dir=v/zscale;
    float3 delta=(float3)(0.f,0.f,314.f)-eye;
    float center=dot(delta,dir);
    float3 closest=delta-center*dir;
    float reach2=840.f*840.f-dot(closest,closest);
    if(reach2<=0.f) return;
    float radius=sqrt(reach2);
    float begin=fmax(0.f,center-radius), end=fmin(zscale*depth[i],center+radius);
    if(end<=begin) return;
    float clock=cam[0].w;
    float3 scatter=0.f;
    float transmission=1.f;
    float3 advect=(float3)(5.8f,11.f,3.f)*clock;
    const float ds=14.25f;
    for(float s=begin;s<end;s+=ds) {
        float width=fmin(end-s,ds);
        float3 p=eye+dir*(s+width*.5f);
        if (p.z<45.f || p.z>918.f) continue;
        float3 q=p-advect;
        float4 a=hash_noise(noise,q*.0069f);
        float4 b=hash_noise(noise,spin(q+43.f*a.xyz)*.014f+.033f*clock);
        float4 c=hash_noise(noise,spin(q+b.xyz*18.f)*.031f);
        float4 d=hash_noise(noise,(q+15.f*b.xyz+8.f*c.xyz)*.084f);
        float uneven=.81f*a.w+.51f*b.w+.43f*c.w+.25f*d.w;
        float height=p.z+91.f*a.x+83.f*b.y+24.f*c.z;
        float humid=smoothstep(186.f,427.f,height)*(1.f-smoothstep(665.f,907.f,height));
        float lobe=1.f-smoothstep(220.f,725.f,length(p-(float3)(36.f,87.f,323.f)));
        float haze=smoothstep(46.f,181.f,p.z)*.000145f;
        float clouds=.0021f*humid*smoothstep(-.2f,.62f,uneven)*clamp(1.f+c.y,0.f,1.8f);
        float optical=lobe*width*(clouds+haze);
        if (optical<.000001f) continue;
        float3 flux=0.f;
        for(int j=0;j<4;++j) {
            float3 u=lamps[2*j].xyz-p;
            float d2=dot(u,u);
            float along=dot(u,dir)*native_rsqrt(1490.f+d2);
            float phase=.95f+.36f*along;
            flux += lamps[j*2+1].xyz*(phase*492.f/(8390.f+d2));
        }
        float foreground=1.f-smoothstep(center-138.f,center+70.f,s);
        float opaque=1.f-native_exp(-optical);
        float3 colour=flux*(float3)(1.f,.87f,.83f);
        float path=mix(main.w,1.f,foreground);
        scatter += colour*(path*transmission*opaque);
        transmission *= 1.f-opaque*foreground;
    }
    rays[i]=(float4)(scatter+transmission*main.xyz,main.w*transmission);
    if (((x|y)&1)==0 && transmission<.9997f) {
        int stride=((w+1)/2)*((h+1)/2);
        int pixel=(y/2)*((w+1)/2)+x/2;
        float len=fmax(1.f,fmin(center,end)-begin);
        for(int j=0;j<(int)cam[5].w;++j) {
            int idx=j*stride+pixel;
            float u=clamp(((cam[2].w+cam[3].w*j)*zscale-begin)/len,0.f,1.f);
            deep[idx]=convert_uchar_sat_rte(deep[idx]*mix(1.f,transmission,u));
        }
    }
}
"""


@lru_cache(maxsize=1)
def lamps(t):
    # Low-order light field outside the detailed volume. The light is
    # clustered in four height bands with continuously weighted centres.
    out = np.zeros((8,4),dtype='f')
    for j in range(4):
        out[2*j,:3] = (0,0,149+98*j)
        out[2*j,3] = 1.
    for e in events(t):
        age = e.age
        if age>5.5:
            continue
        j = 2*min(3,e.level//3)
        power = e.power * (-expm1(-31.*age)) * exp(-1.74*age)
        if e.style in ('final','ember'):
            power *= 1.5
        elif e.style=='scatter':
            power *= 3.8
        elif e.style in ('field','crackle','strobe','flower'):
            power *= .22
        elif e.style in ('bar','split','thick','sphere'):
            # Clean comets put far less light into the low cloud.
            power *= .34
        p = e.origin+np.array(e.velocity)*(-expm1(-.72*age)/.72)
        out[j,:3] += p*power
        out[j,3] += power
        out[j+1,:3] += np.array(e.tint)**1.3*power
    out[::2,:3] /= out[::2,3:4]
    # Smooth saturation in the multiply scattered light.
    total = out[1::2,0].sum()
    out[1::2,:3] /= 1.+total/99.
    return out


def integrate(cl, cam, t, table, z, noise, rays, visibility):
    cl.run('haze_deck',(cam['width'],cam['height']),table,z,noise,cl.buffer(lamps(t)),
           rays,visibility)


def split_clouds(t,wind):
    """Irregular banks of smoke around each secondary burst.

    Older material is advected into the northern wake. Fresh fragments
    continue outward from the flash and light the nearest part of the bank.
    A few much larger, fainter eddies carry the residual colour of the show.
    """
    from random import Random
    for e in events(t):
        a = e.age
        if e.style!='scatter' or a>5.:
            continue
        r = Random(e.seed+7862)
        p = np.array(e.origin)
        v = np.array(e.velocity)
        color = np.array(e.tint)**.79
        if color[1]>color[0]:
            color = color*.52+np.array([1., .68, .28])*.48
        color = color*.988+.012
        energy = 3.27*e.power*(-expm1(-15.*a))*exp(-1.25*a)
        if color[1]>.37:
            energy *= .51
        origin = p+v*(-expm1(-2.5*a)/2.5)+wind(a,p[2])
        yield origin, 23.+43*a, (0,0,0), .155*(-expm1(-8*a))/(1.+a)**2.13
        for i in range(7):
            direction = np.array([r.uniform(-1.,1.) for _ in range(3)])
            speed = r.uniform(9.,43.)
            core = origin + direction*(speed*(-expm1(-.8*a))+.8)
            support = r.uniform(13.,33.)+r.uniform(9.,21.)*a
            opacity = .134*r.uniform(.22,1.38)*(-expm1(-14*a))/(1.+a)**1.81
            yield core,support,(0,0,0),opacity
            if i<4 and a<2.9:
                yield core,92.,color*(823.*energy*r.uniform(.4,1.6)),0.
        if a<2.9:
            yield p+v*a*.6,128.,color*(2150.*energy),0.
