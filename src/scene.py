"""Run inside Blender via build.py. Render a linear plate with full-resolution Z."""
import json
from pathlib import Path
import sys
import time

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'src'))
from optics import TIMES, description


def enable_gpu():
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'HIP'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == 'HIP' and '9070' in d.name
        if d.use:
            print('Rendering on', d.name)
    if not any(d.use for d in prefs.devices):
        raise RuntimeError('Expected RX 9070 XT (HIP)')


def setup(settings):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    render = s.render
    render.engine = 'CYCLES'
    enable_gpu()
    c = s.cycles
    c.device = 'GPU'
    c.samples = settings['samples']
    c.max_bounces = 3
    c.diffuse_bounces = 1
    c.glossy_bounces = 2
    c.transmission_bounces = 2
    c.transparent_max_bounces = 4
    c.use_adaptive_sampling = False
    c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'
    c.sample_clamp_indirect = 40
    render.resolution_percentage = 100
    render.resolution_x, render.resolution_y = settings['size']
    render.fps = 24
    render.film_transparent = False
    s.unit_settings.system = 'METRIC'
    s.frame_start = 1
    s.frame_end = 288
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.preferences.filepaths.file_preview_type = 'NONE'
    return s


def add_camera(scene, shot, t, size):
    spec = description(shot, t, *size)
    data = bpy.data.cameras.new(shot)
    data.lens, data.sensor_width = spec['lens'], 36
    data.sensor_fit = 'HORIZONTAL'
    if spec['ortho']:
        data.type = 'ORTHO'
        data.ortho_scale = spec['ortho'] * size[0]/size[1]
    data.clip_start = .25
    data.clip_end = 32000
    data.display_size = 9
    obj = bpy.data.objects.new(shot, data)
    scene.collection.objects.link(obj)
    obj.location = spec['eye']
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = Matrix((spec['right'], spec['up'], -Vector(spec['forward']))).transposed().to_quaternion()
    return obj


def shutter(s, camera, shot, t, size, offsets=range(-2,3)):
    """Real camera motion during exposure, sampled by Cycles."""
    if shot != 'hero':
        return
    center = s.frame_current
    fps = s.render.fps
    s.render.use_motion_blur = True
    from optics import SHUTTER
    s.render.motion_blur_shutter = fps*SHUTTER
    previous = None
    for offset in offsets:
        pose = description(shot, t+offset/fps, *size)
        camera.location = pose['eye']
        q = Matrix((pose['right'],pose['up'],-Vector(pose['forward']))).transposed().to_quaternion()
        if previous and previous.dot(q)<0:
            q.negate()
        previous = q
        camera.rotation_quaternion = q
        camera.keyframe_insert(data_path='location',frame=center+offset)
        camera.keyframe_insert(data_path='rotation_quaternion',frame=center+offset)
    s.frame_set(center)


def illumination(s):
    collection = bpy.data.collections.new('Light • Sky and facade')
    s.collection.children.link(collection)
    world = bpy.data.worlds.new('Taipei • Midnight')
    s.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    bg = nodes.get('Background')
    bg.inputs[0].default_value = (.024,.040,.065,1)
    paths = nodes.new('ShaderNodeLightPath')
    mix = nodes.new('ShaderNodeMixRGB')
    mix.inputs[1].default_value = bg.inputs[0].default_value
    mix.inputs[2].default_value = (.002,.003,.006,1)
    links.new(paths.outputs['Is Camera Ray'], mix.inputs[0])
    links.new(mix.outputs[0], bg.inputs[0])
    paths.location = (-650,120)
    mix.location = (-370,180)
    from skylight import sun
    sun(collection, 'Blue skylight', (500,-700,800), (.55,.75,1), .13, 25)


def make_clay(s):
    clay = bpy.data.materials.new('Porcelain')
    clay.use_nodes = True
    bsdf = clay.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (.62,.58,.53,1)
    bsdf.inputs['Roughness'].default_value = .68
    for obj in s.objects:
        if obj.type=='MESH':
            for slot in obj.material_slots:
                slot.material = clay


def build(settings):
    tic = time.perf_counter()
    shot = settings['shot']
    t = settings['time']
    night = shot in TIMES
    s = setup(settings)
    s.frame_set(round(t*24)+1)
    s.camera = add_camera(s, shot, t, settings['size'])
    if night:
        shutter(s, s.camera,shot,t,settings['size'])
        illumination(s)
        import show
        show.lights(s, t)
        show.reflection_mesh(s,t)
    else:
        import skylight
        skylight.build(s,shot)
    import tower
    tower.build(night=night)
    print('Tower ready', round(time.perf_counter()-tic,2), flush=True)
    if night and settings['city']:
        import city
        city.build()
        print('City ready', round(time.perf_counter()-tic,2), flush=True)
    if 'clay' in shot:
        make_clay(s)
    if not night and shot.endswith('corner'):
        skylight.floor(s,'clay' in shot)
    if night:
        s.view_layers[0].pass_alpha_threshold = 0.
        s.view_layers[0].use_pass_z = True
        s.view_layers[0].use_pass_normal = True
        s.render.image_settings.media_type = 'MULTI_LAYER_IMAGE'
        s.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'
        s.render.image_settings.exr_codec = 'NONE'
        s.render.image_settings.color_depth = '32'
    else:
        s.render.image_settings.file_format = 'PNG'
        s.render.image_settings.color_mode = 'RGB'
        s.view_settings.view_transform = 'AgX'
        s.view_settings.look = 'AgX - Medium High Contrast'
    s.render.filepath = settings['plate']
    start = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    print('Blender rendering', round(time.perf_counter()-start,2),'sec', flush=True)


if __name__ == '__main__':
    job = json.loads(Path(sys.argv[-1]).read_text(encoding='utf8'))
    if 'archive' in job:
        import archive
        archive.write(job)
    elif 'verify' in job:
        import archive
        archive.verify(job)
    else:
        build(job)
