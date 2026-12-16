"""A real 3-D extinction and emission texture inside the .blend.

VDB grid loading in Blender 5.2 may still require the original external file
after Pack All. Instead, tile Z slices in a linear EXR inside the blend and
sample the two adjacent slices with bilinear interpolation. The generated
texture coordinates are local to the volume, so the view can move freely.
"""
import math
import numpy as np
import bpy


def packed_image(name, values, columns, rows):
    nz, ny, nx, _ = values.shape
    atlas = np.zeros((rows*columns,ny,nx,4),dtype='f')
    atlas[:nz] = values
    pixels = atlas.reshape(rows,columns,ny,nx,4).transpose(0,2,1,3,4)
    image = bpy.data.images.new(name, nx*columns, ny*rows, alpha=True, float_buffer=True)
    image.colorspace_settings.name = 'Non-Color'
    image.alpha_mode = 'CHANNEL_PACKED'
    image.pixels.foreach_set(pixels.ravel())
    image.pack()
    return image


def sample_material(label, values):
    nz,ny,nx,_ = values.shape
    # Keep the quotient exact on GPU shader backends at atlas row changes.
    columns = 2**round(math.log2(math.sqrt(nz*ny/nx)))
    rows = math.ceil(nz/columns)
    tex = packed_image(label,values,columns,rows)
    m = bpy.data.materials.new(label)
    m.use_nodes = True
    tree = m.node_tree
    tree.nodes.clear()
    link = tree.links.new

    def node(kind,x,y,title=''):
        a = tree.nodes.new('ShaderNode'+kind)
        a.location = x,y
        a.label = title
        return a

    def set_value(target,value):
        if isinstance(value,bpy.types.NodeSocket):
            link(value,target)
        else:
            target.default_value = value

    def math_node(op,x,y,a,b=0):
        n = node('Math',x,y)
        n.operation = op
        set_value(n.inputs[0],a)
        set_value(n.inputs[1],b)
        return n.outputs[0]

    coord = node('TexCoord',-2030,0)
    scale = node('VectorMath',-1780,0,'XYZ to atlas cells')
    scale.operation = 'MULTIPLY'
    scale.inputs[1].default_value = (1/columns,1/rows,nz)
    link(coord.outputs['Generated'],scale.inputs[0])
    sep = node('SeparateXYZ',-1550,0)
    link(scale.outputs[0],sep.inputs[0])
    raw = math_node('SUBTRACT',-1350,0,sep.outputs['Z'],.5)
    z0 = math_node('FLOOR',-1160,170,raw)
    z1 = math_node('ADD',-965,-265,z0,1.)
    frac = math_node('FRACT',-1140,495,raw)

    def slab(z, y, title):
        col = math_node('MODULO',-747,y,z,columns)
        pos = math_node('MULTIPLY',-747,y-174,z,1./columns)
        row = math_node('FLOOR',-542,y-174,pos)
        off = node('CombineXYZ',-323,y)
        link(col,off.inputs[0])
        link(row,off.inputs[1])
        uv = node('VectorMath',-108,y)
        uv.operation = 'MULTIPLY_ADD'
        uv.inputs[1].default_value = (1/columns,1/rows,0.)
        link(off.outputs[0],uv.inputs[0])
        link(scale.outputs[0],uv.inputs[2])
        sample = node('TexImage',127,y,title)
        sample.image = tex
        sample.interpolation = 'Linear'
        sample.extension = 'CLIP'
        link(uv.outputs[0],sample.inputs[0])
        return sample.outputs['Color'],sample.outputs['Alpha']

    L0,T0 = slab(z0,325,'Slice k')
    L1,T1 = slab(z1,-165,'Slice k + 1')
    radiance = node('Mix',477,327,'Scattered light / m')
    radiance.data_type = 'RGBA'
    for i,v in zip((0,6,7),(frac,L0,L1)):
        link(v,radiance.inputs[i])
    tau = node('Mix',477,-136,'Extinction / m')
    tau.data_type = 'FLOAT'
    for i,v in zip((0,2,3),(frac,T0,T1)):
        link(v,tau.inputs[i])
    assert all(edge.is_valid and edge.to_socket.enabled for edge in tree.links)
    emit = node('Emission',719,300)
    absorb = node('VolumeAbsorption',719,0)
    absorb.inputs['Color'].default_value = (0.,0.,0.,1.)
    link(tau.outputs[0],absorb.inputs['Density'])
    link(radiance.outputs[2],emit.inputs['Color'])
    add = node('AddShader',956,125)
    link(emit.outputs[0],add.inputs[0])
    link(absorb.outputs[0],add.inputs[1])
    link(add.outputs[0],node('OutputMaterial',1198,125).inputs['Volume'])
    m.cycles.emission_sampling = 'NONE'
    m.cycles.volume_step_rate = 3.0
    return m


def attach(scene, shot, path):
    label = 'Smoke • '+shot
    with np.load(path) as data:
        start,end = data['start'],data['end']
        mat = sample_material(label,data['grid'])
    points = [(x,y,z) for z in (start[2],end[2])
              for y in (start[1],end[1]) for x in (start[0],end[0])]
    faces = [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]
    mesh = bpy.data.meshes.new(label)
    mesh.from_pydata(points,[],faces)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(label,mesh)
    obj.display_type = 'WIRE'
    obj.visible_shadow = obj.visible_glossy = obj.visible_diffuse = False
    obj.visible_transmission = False
    scene.collection.objects.link(obj)
    return obj

