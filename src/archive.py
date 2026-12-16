"""Three linked scene snapshots, no script execution or external assets required."""
from pathlib import Path

import bpy
from mathutils import Vector

import city
import packed_smoke
import scene
import show
import tower
from optics import TIMES, STUDIES, description, spec

LABELS = {'open':'01   Ignition', 'hero':'02   Ascent', 'wide':'03   Finale'}


def gallery_name(key):
    if key in LABELS:
        return 'Still • '+LABELS[key]
    title = key.removeprefix('tower_').replace('_', ' ').title()
    return f'Study • {STUDIES.index(key)+1:02}   {title}'


def gallery(files):
    """Pack finished work for comparison in the Image Editor, never as scene textures."""
    if not files:
        return
    for key, filename in files.items():
        image = bpy.data.images.load(filename, check_existing=False)
        image.name = gallery_name(key)
        image.use_fake_user = True
        image.pack()
        assert image.packed_file
        if key == 'hero':
            for screen in bpy.data.screens:
                if not screen.name.startswith('Rendering'):
                    continue
                for area in screen.areas:
                    if area.type == 'IMAGE_EDITOR':
                        area.spaces.active.image = image
                        print('Still viewer',screen.name,image.name)


def group_effects(s, shot):
    """Keep one switch in the Outliner for all shot-specific effects and their lights."""
    label = LABELS[shot]
    root = bpy.data.collections.new('Show • '+label)
    root.color_tag = 'COLOR_02'
    s.collection.children.link(root)
    for obj in list(s.collection.objects):
        if obj.name.startswith(('Show •', 'Smoke •')):
            root.objects.link(obj)
            s.collection.objects.unlink(obj)
    for group in list(s.collection.children):
        if group.name.startswith('Light • Fireworks'):
            root.children.link(group)
            s.collection.children.unlink(group)
            group.name = 'Light • Fireworks • '+label[:2]
        elif group.name.startswith('Light • Architectural'):
            group.name = 'Light • Architectural • '+label[:2]
            group.color_tag = 'COLOR_03'


def city_air(world):
    """Approximate the Python aerial perspective inside a standalone .blend.

    Only camera paths on the city need this. It costs a few scalar operations
    per hit and leaves reflected firework paths and the actual smoke alone.
    """
    for node in world.node_tree.nodes:
        if node.type == 'MIX_RGB':
            node.inputs[2].default_value = (.013, .014, .018, 1.)
    group = bpy.data.node_groups.new('Air • Taipei basin', 'ShaderNodeTree')
    group.interface.new_socket(name='Surface',in_out='INPUT',socket_type='NodeSocketShader')
    group.interface.new_socket(name='Surface',in_out='OUTPUT',socket_type='NodeSocketShader')
    link = group.links.new

    def create(kind,x,y):
        n = group.nodes.new(kind)
        n.location = x,y
        return n

    def scalar(op,x,left,right=None):
        n = create('ShaderNodeMath',x,310)
        n.operation = op
        link(left,n.inputs[0])
        if right is not None:
            n.inputs[1].default_value = right
        return n.outputs[0]

    path = create('ShaderNodeLightPath',-1030,310)
    distance = scalar('MULTIPLY',-816,path.outputs['Ray Length'],-1/4260)
    trans = scalar('EXPONENT',-620,distance)
    amount = scalar('SUBTRACT',-424,trans,1.)
    factor = scalar('MULTIPLY',-230,amount,-.91)
    primary = create('ShaderNodeMath',-25,310)
    primary.operation = 'MULTIPLY'
    link(factor,primary.inputs[0])
    link(path.outputs['Is Camera Ray'],primary.inputs[1])
    color = create('ShaderNodeEmission',-23,-155)
    color.inputs[0].default_value = (.012,.011,.0134,1)
    mix = create('ShaderNodeMixShader',205,0)
    link(primary.outputs[0],mix.inputs[0])
    link(create('NodeGroupInput',-28,4).outputs[0],mix.inputs[1])
    link(color.outputs[0],mix.inputs[2])
    link(mix.outputs[0],create('NodeGroupOutput',420,0).inputs[0])
    for material in bpy.data.materials:
        if not material.name.startswith('Xinyi | '):
            continue
        tree = material.node_tree
        output = next(n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL')
        surface = output.inputs['Surface']
        shader = surface.links[0].from_socket
        air = tree.nodes.new('ShaderNodeGroup')
        air.node_tree = group
        air.location = output.location
        output.location.x += 256
        tree.links.new(shader,air.inputs[0])
        tree.links.new(air.outputs[0],surface)


def glare(s):
    """Approximate optical bloom for F12 previews in the saved Blender file."""
    tree = bpy.data.node_groups.new('Lens • '+s.name,'CompositorNodeTree')
    s.compositing_node_group = tree
    tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    src = tree.nodes.new('CompositorNodeRLayers')
    src.scene = s
    src.location = (-280,0)
    g = tree.nodes.new('CompositorNodeGlare')
    g.inputs['Type'].default_value = 'Bloom'
    g.inputs['Quality'].default_value = 'High'
    g.inputs['Size'].default_value = .41
    g.inputs['Strength'].default_value = .39
    g.inputs['Threshold'].default_value = .62
    out = tree.nodes.new('NodeGroupOutput')
    out.location = (282,0)
    tree.links.new(src.outputs['Image'],g.inputs['Image'])
    tree.links.new(g.outputs['Image'],out.inputs['Image'])


def viewports():
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != 'VIEW_3D':
                continue
            view = area.spaces.active
            view.clip_start = .33
            view.clip_end = 32000
            view.shading.type = 'SOLID'
            view.shading.color_type = 'MATERIAL'
            view.shading.show_cavity = True
            view.shading.cavity_type = 'SCREEN'
            view.shading.background_type = 'WORLD'
            view.region_3d.view_location = (0,0,259.)
            view.region_3d.view_distance = 768
            view.region_3d.view_perspective = 'CAMERA'
            view.region_3d.view_camera_zoom = 20
            view.overlay.show_overlays = False


def write(job):
    base = scene.setup(job)
    scene.illumination(base)
    base.world.color = (.008,.011,.016)
    tower.build(night=True)
    city.build()
    city_air(base.world)
    model = bpy.data.collections['101 · Tower']
    model.color_tag = 'COLOR_04'
    model['Height (m)'] = 508.
    model['Roof level (m)'] = 438.
    model['Office floor spacing (m)'] = tower.OFFICE
    model['Deck levels (m)'] = [round(z, 1) for z in tower.DECKS]
    bpy.data.collections['City | Xinyi and distant basin'].color_tag = 'COLOR_05'
    group = bpy.data.collections.new('Cameras • 01 – 03')
    group.color_tag = 'COLOR_06'
    base.collection.children.link(group)
    cameras = {}
    for name,moment in TIMES.items():
        obj = scene.add_camera(base,name,moment,job['size'])
        obj.name = 'Camera • '+LABELS[name]
        obj.data.passepartout_alpha = 1.
        group.objects.link(obj)
        base.collection.objects.unlink(obj)
        cameras[name] = obj
    # Copy the scene root before adding any time-specific objects. Subcollections,
    # including the city and tower, are shared across all three camera views.
    base.camera = cameras['hero']
    scenes = {'hero':base, 'open':base.copy(), 'wide':base.copy()}
    for shot,s in scenes.items():
        t = TIMES[shot]
        s.name = LABELS[shot]
        s['Shot time (s)'] = t
        s.camera = cameras[shot]
        s.frame_set(round(24*t)+1)
        s.timeline_markers.new('Snapshot • '+LABELS[shot], frame=s.frame_current)
        s.render.filepath = '//preview_'+shot+'.png'
        s.render.image_settings.file_format = 'PNG'
        s.view_settings.view_transform = 'AgX'
        s.view_settings.look = 'AgX - Medium High Contrast'
        s.cycles.volume_bounces = 0
        s.cycles.volume_step_rate = 1.3
        s.cycles.volume_max_steps = 512
        show.lights(s,t)
        show.reflection_mesh(s,t,preview=True)
        packed_smoke.attach(s,shot,scene.ROOT/'.work'/f'{shot}_volume.npz')
        group_effects(s,shot)
        glare(s)
        print('Snapshot',s.name,len(s.objects),'objects',flush=True)
    bpy.context.window.scene = base
    # Sample a short genuine orbit on the inspection camera. The two linked
    # scenes have their own fixed active camera. Firework geometry is a still.
    base.use_preview_range = True
    center = round(24*TIMES['hero'])+1
    base.frame_preview_start,base.frame_preview_end = center-26,center+33
    base.frame_set(center)
    scene.shutter(base,base.camera,'hero',TIMES['hero'],job['size'],range(-28,36))
    viewports()
    gallery(job.get('gallery'))
    notes = bpy.data.texts.new('讀我 • README')
    notes.write("""台北 101 跨年煙火
上方場景選單可切換三張不同時刻的構圖。預設是近景。
塔樓與街區共用網格。煙火和發光體積各自保留該時刻的空間資料。
上方場景 01、02、03 分別對應第 40、133、256 格。影格 1 為 0 秒。
近景相機在 107 到 166 格有飛行關鍵影格，可以拖曳時間軸觀察視差。
回到第 133 格就能看到原始機位。Show 群組內含火星、煙與照到外牆的閃光。
在大綱視圖展開 101 · Tower，就可以分別檢查八節、基座、古錢和塔冠。
這個檔案的煙和火星固定在取樣瞬間，連續時間的變化由專案程式計算。
按數字鍵盤 0 離開攝影機，上方工具列的雙圓圖示可切換輔助顯示。
F12 是純 Blender 的立體預覽，適合轉動視角、檢查材質。
正式圖另有逐顆火星、細煙、動態模糊及鏡頭調色，請用專案內的
python -B src/build.py all 重新生成。任意時間取樣見 README.md。
""")
    if job.get('gallery'):
        notes.write('在影像編輯器選 Still 看三張定稿，選 Study 看素模和日景。\n')
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=job['archive'],compress=True)


def orbit_clearance():
    """Measure the proposed orbit against the actual model, in metres.

    This checks the centre of the CG lens at half-frame intervals. It does
    not test unmodelled objects or the transitions to the aerial cameras.
    """
    from mathutils.bvhtree import BVHTree
    deps = bpy.context.evaluated_depsgraph_get()
    samples = [(3+i/48., Vector(spec('hero', 3+i/48.)[0])) for i in range(241)]
    nearest = [(float('inf'), '') for _ in samples]
    for group in ('101 · Tower', 'City | Xinyi and distant basin'):
        for obj in bpy.data.collections[group].all_objects:
            if obj.type != 'MESH':
                continue
            matrix = obj.matrix_world
            inverse = matrix.inverted()
            bounds = [matrix @ Vector(p) for p in obj.bound_box]
            lo = [min(p[k] for p in bounds) for k in range(3)]
            hi = [max(p[k] for p in bounds) for k in range(3)]
            tests = []
            for i, (_, p) in enumerate(samples):
                lower = sum(max(0., lo[k]-p[k], p[k]-hi[k])**2 for k in range(3))
                if lower < nearest[i][0]**2:
                    tests.append((i, p))
            if not tests:
                continue
            tree = BVHTree.FromObject(obj, deps)
            for i, p in tests:
                point = tree.find_nearest(inverse @ p)[0]
                if point is not None:
                    nearest[i] = min(nearest[i], ((matrix @ point-p).length, obj.name))
            del tree
    assert all(0 < d < float('inf') for d, _ in nearest), 'Invalid orbit sample'
    distance, name = min(nearest)
    t = samples[nearest.index((distance, name))][0]
    print(f'Orbit clearance {distance:.3f} m at {t:.4f} s from {name}')
    print(f'Hero clearance {nearest[120][0]:.3f} m at 5.5 s')


def verify(job):
    """Open as a new project and inspect the packaged data, optionally render a preview."""
    bpy.ops.wm.open_mainfile(filepath=job['verify'],load_ui=False)
    scene.enable_gpu()
    print('Current scene:',bpy.context.scene.name)
    assert len(bpy.data.scenes)==3
    assert bpy.context.scene.name == LABELS['hero']
    for shot,title in LABELS.items():
        s = bpy.data.scenes[title]
        assert s.camera.name=='Camera • '+title
        assert s.render.engine=='CYCLES' and s.cycles.device=='GPU'
        assert any(o.name.startswith('Show •') for o in s.objects)
        assert 'Smoke • '+shot in s.objects
        assert s.frame_current == round(24*TIMES[shot])+1
        expected = description(shot,TIMES[shot],1920,1080)
        assert (s.camera.location - Vector(expected['eye'])).length < .003
        direction = s.camera.rotation_quaternion @ Vector((0,0,-1))
        assert (direction - Vector(expected['forward'])).length < .0001
        print(title,'camera',tuple(s.camera.location),len(s.objects))
    hero = bpy.context.scene
    origin = hero.frame_current
    assert hero.frame_preview_end-hero.frame_preview_start == 59
    for frame in (hero.frame_preview_start, hero.frame_preview_end, origin):
        hero.frame_set(frame)
        expected = description('hero',(frame-1)/24,1920,1080)
        print('Orbit',frame,tuple(hero.camera.location))
        assert (hero.camera.location - Vector(expected['eye'])).length < .003
    for image in bpy.data.images:
        if image.type=='RENDER_RESULT':
            continue
        print('Image',image.name,list(image.size),bool(image.packed_file))
        if image.users:
            assert image.packed_file and min(image.size)>0
    for key, filename in job.get('gallery',{}).items():
        packed = bpy.data.images[gallery_name(key)].packed_file
        assert packed.data == Path(filename).read_bytes(), f'Different packed {key} still'
    for title in LABELS.values():
        group = bpy.data.collections['Show • '+title]
        assert len(group.objects)>=2 and len(group.children)==1
    assert len(bpy.data.collections['Cameras • 01 – 03'].objects) == 3
    tower_collection = bpy.data.collections['101 · Tower']
    z = [float(v[2]) for o in tower_collection.objects for v in o.bound_box]
    print('Tower bounds',min(z),max(z),'m')
    assert abs(min(z)) < .01 and abs(max(z)-508) < .01
    orbit_clearance()
    for shot in job.get('previews',[]):
        s = bpy.data.scenes[LABELS[shot]]
        bpy.context.window.scene = s
        s.render.resolution_x = job['width']
        s.render.resolution_y = round(job['width']*9/16)
        s.cycles.samples = job['samples']
        s.render.filepath = str(scene.ROOT/'.work'/f'preview_{shot}.png')
        bpy.ops.render.render(write_still=True,scene=s.name)
    print('Archive validated',flush=True)

