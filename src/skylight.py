"""Procedural daylight and soft studio illumination for the architectural studies."""
import bpy
from math import radians
from mathutils import Vector


def sun(group, name, xyz, color, intensity, angle):
    data = bpy.data.lights.new(name,'SUN')
    data.energy, data.color = intensity, color
    data.angle = radians(angle)
    key = bpy.data.objects.new(name,data)
    key.location = xyz
    key.rotation_euler = (-Vector(xyz)).to_track_quat('-Z','Y').to_euler()
    group.objects.link(key)


def build(scene, shot):
    clay = 'clay' in shot
    group = bpy.data.collections.new('Studio')
    scene.collection.children.link(group)
    world = bpy.data.worlds.new('Softbox' if clay else 'High cloud over the basin')
    scene.world = world
    world.use_nodes = True
    tree = world.node_tree
    tree.nodes.clear()
    link = tree.links.new

    def node(kind,x,y):
        n = tree.nodes.new('ShaderNode'+kind)
        n.location = x,y
        return n

    coord = node('TexCoord',-1400,100)
    split = node('SeparateXYZ',-1190,90)
    link(coord.outputs['Generated'],split.inputs[0])
    elevation = node('Math',-950,60)
    elevation.operation = 'MULTIPLY_ADD'
    elevation.inputs[1].default_value = .5
    elevation.inputs[2].default_value = .5
    link(split.outputs[2],elevation.inputs[0])
    grad = node('ValToRGB',-720,160)
    if clay:
        stops = [(0.,(.32,.34,.37)),(.40,(.57,.61,.64)),(.6,(.73,.76,.78)),(1.,(.94,.94,.94))]
    else:
        stops = [(0.,(.17,.19,.205)),(.40,(.45,.491,.52)),(.50,(1.34,1.56,1.73)),
                 (.615,(.36,.82,1.57)),(.82,(.12,.36,.85)),(1.,(.085,.212,.57))]
    if shot.endswith('crown'):
        stops = [(0.,(.31,.32,.33)), (.45,(.9,1.05,1.17)),(.57,(1.66,1.92,2.26)),
                 (.75,(.81,1.21,1.87)), (1.,(.47,.72,1.21))]
    ramp = grad.color_ramp
    ramp.interpolation = 'EASE'
    ramp.elements.remove(ramp.elements[1])
    for i,(pos,rgb) in enumerate(stops):
        e = ramp.elements.new(pos) if i else ramp.elements[0]
        e.position = pos
        e.color = (*rgb,1)
    link(elevation.outputs[0],grad.inputs[0])
    sky = grad.outputs[0]
    if not clay:
        # Broad bands of high cloud are reflected in the glass as well as seen
        # by the camera. Projecting a 3-D noise along the view avoids UV seams.
        scale = node('VectorMath',-1160,-145)
        scale.operation = 'MULTIPLY'
        street = shot.endswith('street')
        scale.inputs[1].default_value = (1.68,2.04,2.83) if street else (1.37,1.,4.1)
        link(coord.outputs['Generated'],scale.inputs[0])
        noise = node('TexNoise',-943,-185)
        noise.inputs['Scale'].default_value = 3.35
        noise.inputs['Detail'].default_value = 6.4
        noise.inputs['Roughness'].default_value = .53
        noise.inputs['Distortion'].default_value = .25
        link(scale.outputs[0],noise.inputs[0])
        clouds = node('MapRange',-698,-168)
        clouds.inputs[1].default_value = .383 if street else .462
        clouds.inputs[2].default_value = .619 if street else .721
        clouds.inputs[4].default_value = 1. if street else .72
        link(noise.outputs['Fac'],clouds.inputs[0])
        factor = node('MapRange',-451,-313)
        factor.inputs[1].default_value = -.07
        factor.inputs[2].default_value = .19
        link(split.outputs[2],factor.inputs[0])
        fac = node('Math',-208,-172)
        fac.operation = 'MULTIPLY'
        link(factor.outputs[0],fac.inputs[0])
        link(clouds.outputs[0],fac.inputs[1])
        veil = node('MixRGB',-7,104)
        link(fac.outputs[0],veil.inputs[0])
        link(sky,veil.inputs[1])
        veil.inputs[2].default_value = (2.12,2.79,3.47,1.) if street else (1.71,1.82,1.92,1.)
        sky = veil.outputs[0]
    if shot.endswith(('street', 'crown')):
        # The bright sky facing the lens and the opposing light reflected
        # by the building have different exposures in this backlit study.
        ray = node('LightPath',-563,-695)
        illumination = node('MixRGB',-311,-713)
        link(ray.outputs['Is Camera Ray'],illumination.inputs[0])
        illumination.inputs[1].default_value = ((.436,.454,.472,1.) if street
                                                else (1.08,.945,.781,1.))
        illumination.inputs[2].default_value = ((.883,1.01,1.02,1.) if street
                                                else (1.25,1.34,1.37,1.))
        balance = node('VectorMath',197,-203)
        balance.operation = 'MULTIPLY'
        link(sky,balance.inputs[0])
        link(illumination.outputs[0],balance.inputs[1])
        sky = balance.outputs[0]
    # A slightly darker sweep keeps the porcelain silhouette separate from
    # its background without underexposing the indirect light on the model.
    if clay or shot.endswith('front'):
        rays = node('LightPath',-467,-330)
        camera = node('MixRGB',-192,65)
        link(rays.outputs['Is Camera Ray'],camera.inputs[0])
        link(sky,camera.inputs[1])
        camera.inputs[2].default_value = (.15,.178,.205,1) if clay else (.89,1.135,1.4,1)
        sky = camera.outputs[0]
    bg = node('Background',250,85)
    link(sky,bg.inputs[0])
    bg.inputs[1].default_value = .7 if clay else .8
    link(bg.outputs[0],node('OutputWorld',504,71).inputs[0])
    if clay:
        sun(group,'Soft key',(-621,-477,760), (1,.965,.925), 5.08, 15)
        sun(group,'Rim', (340,490,250), (.81,.87,1.),1.28,22)
    elif shot.endswith('corner'):
        sun(group,'Afternoon sun',(745,216,550),(1.,.903,.792),7.4,2.7)
    elif shot.endswith('street'):
        sun(group,'Filtered sun',(-591,765,1180),(1.,.968,.945),.34,40.)
    elif shot.endswith('crown'):
        sun(group,'Sunset',(-835,-656,314),(1.,.301,.055),2.07,15.)
    elif shot.endswith(('close','balcony')):
        sun(group,'Noon',(-796,-425,1241),(1.,.932,.86),4.15,8.)
    else:
        sun(group,'Winter sun',(-845,-466,600),(1.,.888,.755),5.6,4.4)


def floor(scene, clay):
    """Empty studio floor with a soft transition into the distant background."""
    mesh = bpy.data.meshes.new('Infinite floor')
    radius = 21000
    mesh.from_pydata([(radius*x,radius*y,-.015) for x,y in
                      [(-1,-1),(1,-1),(1,1),(-1,1)]],[],[(0,1,2,3)])
    obj = bpy.data.objects.new(mesh.name,mesh)
    scene.collection.objects.link(obj)
    mat = bpy.data.materials.new('Ground • Haze')
    mat.use_nodes = True
    mesh.materials.append(mat)
    tree = mat.node_tree
    link = tree.links.new
    bsdf = tree.nodes.get('Principled BSDF')
    tint = (.19,.211,.225,1) if clay else (.42,.43,.446,1)
    bsdf.inputs['Base Color'].default_value = tint
    bsdf.inputs['Roughness'].default_value = .79
    pos = tree.nodes.new('ShaderNodeNewGeometry')
    dist = tree.nodes.new('ShaderNodeVectorMath')
    dist.operation = 'LENGTH'
    link(pos.outputs['Position'],dist.inputs[0])
    fac = tree.nodes.new('ShaderNodeMapRange')
    fac.inputs[1].default_value = 105.
    fac.inputs[2].default_value = 2250.
    link(dist.outputs['Value'],fac.inputs[0])
    fog = tree.nodes.new('ShaderNodeEmission')
    fog.inputs[0].default_value = (.105,.125,.144,1) if clay else (1.07,1.25,1.38,1)
    mix = tree.nodes.new('ShaderNodeMixShader')
    link(fac.outputs[0],mix.inputs[0])
    link(bsdf.outputs[0],mix.inputs[1])
    link(fog.outputs[0],mix.inputs[2])
    link(mix.outputs[0],tree.nodes.get('Material Output').inputs['Surface'])
    mat.cycles.emission_sampling = 'NONE'
