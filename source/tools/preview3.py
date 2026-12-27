import bpy, sys
from mathutils import Vector
args = sys.argv[sys.argv.index('--') + 1:]
glb, outdir = args[0], args[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 24; sc.cycles.max_bounces = 3; sc.cycles.use_denoising = True
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 3.0
sc.view_settings.exposure = 1.5
sc.render.resolution_x, sc.render.resolution_y = 960, 600
for o in bpy.data.objects:
    if 'GLASS' in o.name or o.name.startswith(('ROOF', 'EXT_ground', 'EXT_fence', 'EXT_house', 'CEIL')): o.hide_render = True
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3; sun.rotation_euler = (0.6, 0.3, 0.5)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 24
def shot(name, pos, tgt):
    cam.location = pos; d = Vector(tgt) - Vector(pos); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'{outdir}/{name}.png'; bpy.ops.render.render(write_still=True)
shot('family', (4.6, 8.7, 1.7), (4.0, 5.4, 0.7))
shot('kitchen', (2.0, 4.6, 2.2), (5.2, 1.3, 0.8))
shot('plan', (4.0, 4.5, 14.0), (4.0, 4.5, 0.0))
