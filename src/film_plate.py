"""Blender worker for the film. One persistent scene per batch of camera poses."""
from pathlib import Path
import json
import sys
from time import perf_counter

import bpy
from mathutils import Matrix, Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import film_sparks
sys.modules['sparks'] = film_sparks
from film_flight import PEAK, COUNT, HOLD_LAST, camera
import scene
import show
import film_trim
import variant


def poses(s, width):
    """Sample the same transform as the volumetric camera at shutter centre."""
    c = scene.add_camera(s, 'wide', PEAK, (width,width*9//16))
    s.camera = c
    s.frame_end = COUNT
    c.data.clip_start = .023
    c.data.clip_end = 22000
    prev = None
    for n in range(-1,COUNT+1):
        cam = camera(n,width)
        c.location = cam['eye']
        q = Matrix((cam['right'],cam['up'],-Vector(cam['forward']))).transposed().to_quaternion()
        if prev and prev.dot(q)<0:
            q.negate()
        prev = q
        c.rotation_quaternion = q
        c.keyframe_insert(data_path='location',frame=n+1)
        c.keyframe_insert(data_path='rotation_quaternion',frame=n+1)
        c.data.lens = cam['lens']
        c.data.keyframe_insert(data_path='lens',frame=n+1)


class Show:
    """Regenerate only the moving light and reflection geometry.

    Camera animation never steps the show. During the hold all light sources,
    reflective proxies and their acceleration structures remain unchanged.
    """
    def __init__(self,scene):
        self.scene = scene
        self.time = None
        self.dynamic = set()

    @staticmethod
    def ids():
        return {thing for group in (bpy.data.lights,bpy.data.collections,bpy.data.materials,
                                    bpy.data.meshes,bpy.data.objects) for thing in group}

    def set_time(self,t):
        if t == self.time:
            return
        if self.dynamic:
            bpy.data.batch_remove(ids=tuple(self.dynamic))
            self.dynamic.clear()
        stable = self.ids()
        show.lights(self.scene,t)
        show.reflection_mesh(self.scene,t,detailed=True)
        self.dynamic = self.ids()-stable
        film_trim.practicals(o for o in bpy.data.objects if o in self.dynamic)
        self.time = t


def build(job):
    start = perf_counter()
    width = job['size'][0]
    s = scene.setup(job)
    if job['district']:
        import film_district
        film_district.install()
        import film_skyline
        film_skyline.install()
    poses(s,width)
    scene.illumination(s)
    import tower
    # The small upper display normally carries lettering. Leave its
    # glazing free to catch reflections during this flight.
    tower.light_ribbons = lambda *args: None
    tower.ornaments = film_trim.dress
    tower.build(night=True)
    for mat in bpy.data.materials:
        if any(key in mat.name for key in ('Jade rim','Pearl','Mast flood','Penthouse cove')):
            shader = mat.node_tree.nodes.get('Principled BSDF')
            if shader:
                shader.inputs['Emission Strength'].default_value *= .52
    lights = Show(s)
    import city
    city.build()
    print('Geometry ready',round(perf_counter()-start,2),flush=True)
    if variant.V['look']!='film':
        import studio
        studio.dress(s,variant.V['look'])
    layer = s.view_layers[0]
    layer.pass_alpha_threshold = 0.
    layer.use_pass_z = True
    layer.use_pass_normal = True
    r = s.render
    r.use_persistent_data = True
    r.image_settings.media_type = 'MULTI_LAYER_IMAGE'
    r.image_settings.file_format = 'OPEN_EXR_MULTILAYER'
    r.image_settings.exr_codec = 'NONE'
    r.image_settings.color_depth = '32'
    s.cycles.max_bounces = 2
    s.cycles.glossy_bounces = 1
    s.cycles.use_animated_seed = False
    s.cycles.seed = 7141
    for k, samples, dest in job['plates']:
        start = perf_counter()
        s.frame_set(k+1)
        cam = camera(k,width)
        lights.set_time(cam['time'])
        if variant.V['look']!='film':
            for obj in s.objects:
                if obj.type=='LIGHT' and obj.data.type!='SUN' or obj.name.startswith('Show •'):
                    obj.hide_render = True
        r.use_motion_blur = k>HOLD_LAST
        r.motion_blur_shutter = cam['shutter']
        s.cycles.samples = samples
        path = Path(dest)
        temp = path.with_suffix('.part.exr')
        r.filepath = str(temp)
        bpy.ops.render.render(write_still=True)
        temp.replace(path)
        print('Plate',k,samples,'spp',round(perf_counter()-start,3),'s',flush=True)


if __name__ == '__main__':
    build(json.loads(Path(sys.argv[-1]).read_text(encoding='utf8')))
