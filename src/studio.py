"""Look-development passes of the same geometry: studio clay and wireframe."""
import bpy


def dress(s,look):
    for obj in list(s.objects):
        if obj.type=='LIGHT':
            obj.hide_render = True
    tree = s.world.node_tree
    bg = next(n for n in tree.nodes if n.type=='BACKGROUND')
    for link in list(bg.inputs[0].links):
        tree.links.remove(link)
    mat = bpy.data.materials.new('Look • '+look)
    mat.use_nodes = True
    mt = mat.node_tree
    if look=='clay':
        bg.inputs[0].default_value = (.30,.36,.43,1.)
        bsdf = next(n for n in mt.nodes if n.type=='BSDF_PRINCIPLED')
        bsdf.inputs['Base Color'].default_value = (.60,.57,.53,1.)
        bsdf.inputs['Roughness'].default_value = .7
        from skylight import sun
        sun(s.collection,'Studio key',(-900,-500,900),(1.,.93,.84),2.3,3)
    else:
        bg.inputs[0].default_value = (.004,.010,.020,1.)
        mt.nodes.clear()
        wire = mt.nodes.new('ShaderNodeWireframe')
        wire.use_pixel_size = True
        wire.inputs[0].default_value = .30
        dark = mt.nodes.new('ShaderNodeEmission')
        dark.inputs[0].default_value = (.004,.012,.024,1.)
        line = mt.nodes.new('ShaderNodeEmission')
        line.inputs[0].default_value = (.12,.62,.95,1.)
        mix = mt.nodes.new('ShaderNodeMixShader')
        out = mt.nodes.new('ShaderNodeOutputMaterial')
        mt.links.new(wire.outputs[0],mix.inputs[0])
        mt.links.new(dark.outputs[0],mix.inputs[1])
        mt.links.new(line.outputs[0],mix.inputs[2])
        mt.links.new(mix.outputs[0],out.inputs[0])
    s.view_layers[0].material_override = mat
