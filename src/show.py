"""Physical representations of the show for Blender surfaces and the viewport."""
from math import exp, expm1
import bpy
import numpy as np
from mathutils import Vector

import sparks
import variant
from optics import SHUTTER


def ember_mesh(scene, t, material, preview, *, threshold=None):
    """Only the brightest droplets are needed to estimate reflected sparkle.

    Small tetrahedra keep their apparent size as the viewing direction changes.
    Using the same seeds and clock as the fine pass preserves parallax.
    """
    stars = sparks._stars(t)
    if stars is None:
        return
    particles = sparks.droplets(stars, SHUTTER)
    if particles is None:
        return
    p, q, rgb, key = particles
    if threshold is None:
        threshold = .021 if t < 8 else .049
    keep = rgb.max(axis=1) > threshold
    if not keep.any():
        return
    centers, light = (p[keep]+q[keep])*.5, rgb[keep]
    radius = .033*(1.+sparks._hash(key[keep])*.65)
    corner = np.array([(1,1,1),(-1,-1,1),(-1,1,-1),(1,-1,-1)],dtype='f')
    points = centers[:,None,:]+corner*radius[:,None,None]
    sides = np.array([(0,2,1),(0,1,3),(0,3,2),(1,2,3)],dtype='i')
    tris = 4*np.arange(len(points),dtype='i')[:,None,None]+sides
    label = 'Show • Incandescent dust'
    mesh = bpy.data.meshes.new(label)
    mesh.vertices.add(4*len(points))
    mesh.vertices.foreach_set('co',points.ravel())
    mesh.loops.add(tris.size)
    mesh.loops.foreach_set('vertex_index',tris.ravel())
    mesh.polygons.add(tris.size//3)
    mesh.polygons.foreach_set('loop_start',np.arange(0,tris.size,3,dtype='i'))
    mesh.update()
    values = np.ones((len(points),4,4),dtype='f')
    values[:,:,:3] = light[:,None,:]*(187. if preview and t<8. else 287.)
    attr = mesh.color_attributes.new(name='Radiance',type='FLOAT_COLOR',domain='POINT')
    attr.data.foreach_set('color',values.ravel())
    mesh.materials.append(material)
    obj = bpy.data.objects.new(label,mesh)
    obj.visible_camera = preview
    obj.visible_diffuse = obj.visible_shadow = False
    scene.collection.objects.link(obj)
    return obj


def reflection_mesh(scene, t, preview=False, *, detailed=None):
    """Bright, camera-invisible quads for reflections in glazing and metal.

    These are the same trajectories as the independent spark renderer.
    Crossing two ribbons ensures visibility at grazing angles. Vertex colors
    carry a scene-linear intensity gradient along each burning trail.
    """
    rich = (preview or 3.5 < t < 8.3) if detailed is None else detailed
    paths = sparks.proxy(t, detailed=rich, preview=(preview or detailed is True))
    if not paths:
        return
    points, colors = zip(*paths)
    points = np.asarray(points, dtype='f')
    n, steps, _ = points.shape
    tangent = np.gradient(points,axis=1)
    tangent /= np.maximum(np.linalg.norm(tangent,axis=2,keepdims=True),1.e-6)
    width = np.linspace(.012,.048 if rich else .079,steps,dtype='f').reshape(1,steps,1)
    if preview and 3.5<t<8.3:
        width *= .89
    a = np.cross(tangent, np.array((0.,0.,1.),'f'))
    a /= np.maximum(np.linalg.norm(a,axis=2,keepdims=True),1.e-6)
    b = np.cross(tangent,a)
    cross = np.stack((-a,a,-b,b),axis=2)
    coords = points[:,:,None,:]+cross*width[:,:,None,:]
    start = np.arange(n*steps*4,dtype='i').reshape(n,steps,2,2)[:,:-1,:,0]
    quads = (start[...,None]+np.array([0,1,5,4],'i')).reshape(-1,4)
    color = np.array(colors,dtype='f')
    age = np.linspace(1.,0.,steps,dtype='f')
    light = np.empty((n,steps,4,4),'f')
    flux = np.exp(-5.8*age)*17
    flux[-1] = 40
    light[...,:3] = flux[None,:,None,None]*color[:,None,None,:]
    if rich:
        light[...,:3] *= (1.74,1.57,1.19) if preview else (.68,.66,.71)
        light[...,1:3] *= np.exp(-age[None,:,None,None]*np.array([.83,2.34]))
        light[:,-1,:,:3] *= (1.,1.1,1.29)
    light[...,3] = 1.

    label = 'Show • Reflected trails'
    mesh = bpy.data.meshes.new(label)
    mesh.from_pydata(coords.reshape(-1,3).tolist(),[],quads.tolist())
    att = mesh.color_attributes.new(name='Radiance',type='FLOAT_COLOR',domain='POINT')
    att.data.foreach_set('color', light.ravel())
    mesh.update()
    obj = bpy.data.objects.new(label, mesh)
    obj.visible_camera = preview
    obj.visible_diffuse = obj.visible_shadow = False
    scene.collection.objects.link(obj)
    mat = bpy.data.materials.new(label)
    mat.use_nodes = True
    mat.cycles.emission_sampling = 'NONE'
    mat.diffuse_color = (1,.55,.19,1)
    tree = mat.node_tree
    tree.nodes.clear()
    vc = tree.nodes.new('ShaderNodeVertexColor')
    vc.layer_name = 'Radiance'
    emission = tree.nodes.new('ShaderNodeEmission')
    out = tree.nodes.new('ShaderNodeOutputMaterial')
    vc.location = (-360,0)
    emission.location = (-90,0)
    out.location = (140,0)
    tree.links.new(vc.outputs[0],emission.inputs[0])
    tree.links.new(emission.outputs[0],out.inputs[0])
    mesh.materials.append(mat)
    if rich:
        ember_mesh(scene,t,mat,preview,threshold=.049 if detailed else None)
    return obj


def lamp(group, name, pos, color, energy, size, aim=None):
    data = bpy.data.lights.new(name,'AREA' if aim else 'POINT')
    data.energy = energy
    data.color = color
    obj = bpy.data.objects.new(name,data)
    obj.location = pos
    group.objects.link(obj)
    if aim:
        data.shape = 'RECTANGLE'
        data.size = size
        data.size_y = .67
        obj.rotation_euler = (Vector(aim)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    else:
        data.shadow_soft_size = size
    # Reflections come from bright trajectories, not spheres used to sample flux.
    obj.visible_glossy = False
    return obj


def lights(scene, t):
    lamps = bpy.data.collections.new('Light • Architectural')
    scene.collection.children.link(lamps)
    # The film washes the glass in the colour of each phrase.
    deck = (1.,.887,.722)
    if hasattr(sparks,'facade'):
        deck = tuple(7.*c for c in sparks.facade(t))
    for i in range(variant.LEVELS):
        z = 117.6 + 33.6*i
        for x,y in [(1,0),(0,1),(-1,0),(0,-1)]:
            r = 25.94 if i else 24.1
            lamp(lamps, 'Deck wash', (x*r,y*r,z+.36), deck, 12400, 9.1,
                 (x*22,y*22,z+6.7))
            lamp(lamps, 'Ruyi uplight', (x*28,y*28,z-2.8), (.64,.8,1), 137, 1.1)
        for x,y in [(1,1),(-1,1),(-1,-1),(1,-1)]:
            lamp(lamps, 'Corner lantern', (x*25.3,y*25.3,z+1.06), (1,.26,.062), 292, .8)
    show = bpy.data.collections.new('Light • Fireworks')
    scene.collection.children.link(show)
    for e in sparks.events(t):
        if e.age > 1.75:
            continue
        p = Vector(e.origin)
        power = (exp(-e.age*4.3) + .075*max(1-e.age,0)) * e.power
        p += Vector(e.velocity)*(.079*min(e.age*7,1))
        p.z += .43
        flare = e.style in ('final','ember')
        tint = tuple(x*.77+.23 for x in e.tint)
        intensity = 4.8 if flare else (2.3 if e.style=='rise' else 1.)
        if e.style in getattr(sparks,'MODERN',()) and e.age > 1.2:
            continue
        lamp(show, 'Flash', p, tint, 3300*intensity*power, 1.36)
        if e.style=='cross':
            jet = Vector(e.origin)+Vector(e.velocity)*.021
            lamp(show, 'Amber wash', jet, (1.,.52,.276), 31900*sparks.lip_flash(e), 1.09)
        if e.power > 1.4:
            pos = Vector(e.origin)+Vector(e.velocity)*(-expm1(-e.age*.58)/.58)
            pos.z -= 4.2*e.age**2
            lamp(show, 'Comets', pos, tint, 13700*intensity*e.power*max(1-e.age/1.75,0), 4.2)
            # A broad emitter at the bright corner groups mimics the combined
            # light of a dispersed shower. This also reaches nearby rooftops.
            if flare or e.style == 'rise':
                energy = 73800 if flare else 49000
                col = (1.,.115,.061) if flare else (1,.61,.35)
                lamp(show, 'Reflected by the city', pos, col,
                     energy*max(0,1-e.age/1.75)**.64, 14.)

