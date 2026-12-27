import bpy, sys
from mathutils import Vector
args = sys.argv[sys.argv.index('--') + 1:]
glb, outdir = args[0], args[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 24; sc.cycles.max_bounces = 3
sc.cycles.use_denoising = True
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
sc.render.resolution_x, sc.render.resolution_y = 960, 600
for o in bpy.data.objects:
    if 'GLASS' in o.name or o.name.startswith(('ROOF', 'EXT_ground', 'EXT_fence', 'EXT_house')): o.hide_render = True
    if o.name.startswith('CEIL'): o.hide_render = True
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 24
def shot(name, pos, tgt, hide=()):
    for o in bpy.data.objects:
        if o.name.startswith(hide): o.hide_render = True
    # blender coords: glTF import converts back to z-up
    cam.location = pos; d = Vector(tgt) - Vector(pos); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'{outdir}/{name}.png'; bpy.ops.render.render(write_still=True)
    for o in bpy.data.objects:
        if o.name.startswith(hide): o.hide_render = o.name.startswith(('CEIL', 'ROOF', 'EXT_ground', 'EXT_fence', 'EXT_house')) or 'GLASS' in o.name
shot('dining', (3.2, -0.6, 2.2), (1.4, 2.2, 0.6), hide=('W_S_',))
shot('kitchen', (3.6, 3.4, 2.0), (7.0, 1.4, 1.3))
shot('family', (4.0, 1.2, 2.6), (4.0, 7.0, 0.4))
shot('doll', (-5.5, -6.5, 9.5), (4.0, 4.5, 0.5), hide=('W_S_', 'W_W_'))
