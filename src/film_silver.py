"""Paired grazing lights in the rebates at the module seams.

Evaluate a diffuse wash and a broad reflection from the lamp housing using the
EXR world normals and the actual surfaces. The same lights stay on at every
scale. Occlusion by smoke and lens effects are applied downstream.
"""
import numpy as np
import cv2


def silver_wash(rgb, depth, normal, cam):
    h,w = depth.shape
    x,y,z = cam['eye']
    # A Z pass is measured parallel to the principal axis, not along each ray.
    # Bound the eight decks with a cylinder around the tower. Test the
    # projected extent of the cylinder before reconstructing world points.
    middle = np.dot(np.array([0.,0.,252.])-cam['eye'],cam['forward'])
    valid = np.abs(depth-middle) < 42.+145*abs(cam['forward'][2])
    j,i = np.nonzero(valid)
    if not len(i):
        return
    u,v = (i.astype('f')+.5-w*.5)/cam['focal'],(h*.5-j.astype('f')-.5)/cam['focal']
    def coord(k):
        return (cam['eye'][k]+depth[j,i]*(cam['forward'][k]+cam['right'][k]*u+cam['up'][k]*v))
    a,b = coord(0),coord(1)
    # Use local coordinates at the closest face of each square lantern.
    across,front = np.minimum(abs(a),abs(b)),np.maximum(abs(a),abs(b))
    height = coord(2)
    level = np.clip(np.rint((height-115.5)/33.6),1.,8.)
    rel = height-(117.6+33.6*level)
    keep = (across<12.)&(front>25.7)&(front<28.4)&(rel<1.7)&(rel>-7.8)
    if not keep.any():
        return
    i,j = i[keep],j[keep]
    a,b,altitude = a[keep],b[keep],height[keep]
    f,g = front[keep],rel[keep]
    side = abs(a)>abs(b)
    sign = np.sign(np.where(side,a,b))
    q = np.where(side,b,-a)*sign
    nx,ny,nz = normal[j,i].T
    forward = np.where(side,nx,ny)*sign
    lateral = np.where(side,ny,-nx)*sign
    dz = z-altitude
    df = np.where(side,x,y)*sign-f
    dq = np.where(side,y,-x)*sign-q
    k = 1./np.sqrt(.001+dq*dq+df*df+dz*dz)
    vq,vf,vz = dq*k,df*k,dz*k
    fade = np.clip((f-25.7)*1.6,0,1)*np.clip((28.4-f)*4.7,0,1)
    fade *= np.clip((g+7.8)*.81,0,1)*np.clip((1.7-g)*1.69,0,1)
    fade *= np.clip((12.-abs(q))*.28,0,1)
    base = np.zeros_like(g)
    glint = np.zeros_like(g)
    # Two cool-white luminaires differ slightly in output and tilt.
    for left,power in ((-1.,.48),(1.,1.)):
        lq,lf,lz = 1.49*left-q,29.26-f,-1.47-.32*left-g
        inv = 1./np.sqrt(.82+lq*lq+lf*lf+lz*lz)
        lq*=inv
        lf*=inv
        lz*=inv
        lambert = np.maximum(lq*lateral+lf*forward+lz*nz,0.)
        cone = (.2+.8*np.clip(-left*lq*.27+lf*.69+lz*.61,0.,1.)**3)
        incident = power*cone*inv**2
        base += incident*lambert
        half = (lq+vq)*lateral+(lf+vf)*forward+(lz+vz)*nz
        length = np.sqrt((lq+vq)**2+(lf+vf)**2+(lz+vz)**2+.001)
        glint += incident*np.clip(half/length,0.,1.)**29
    # Preserve the nearly black metal inlays, using the local reflected
    # luminance to approximate albedo. A small glint survives at their rim.
    lum = rgb[j,i]@np.array([.3,.6,.1],'f')
    albedo = np.clip((lum-.023)*4.8,0.,1.)
    energy = fade*((4.44*base+21.6*glint)*albedo+1.18*glint)
    fill = np.zeros_like(depth)
    fill[j,i] = energy
    fill = cv2.GaussianBlur(fill,(9,9),max(.75,w/1510.))
    rgb += fill[...,None]*np.array([.93,.96,1.],'f')
