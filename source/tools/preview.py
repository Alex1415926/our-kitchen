import bpy, math, sys
from mathutils import Vector
args = sys.argv[sys.argv.index('--') + 1:]
glb, outdir = args[0], args[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 12; sc.cycles.use_denoising = False
sc.cycles.max_bounces = 3
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (1, 1, 1, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
for o in bpy.data.objects:
    if 'GLASS' in o.name: o.hide_render = True
sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
for o in bpy.data.objects:
    if o.name.startswith(('CEIL', 'ROOF', 'EXT_ground', 'EXT_fence', 'EXT_house')): o.hide_render = True
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
# top orthographic, 1 px = 6.35mm like the plan crop (157.5 px/m)
cam.data.type = 'ORTHO'
sc.render.resolution_x, sc.render.resolution_y = 920, 880
cam.data.ortho_scale = 1840 / 157.5
cam.data.ortho_scale = 1840 / 157.5
cam.location = (-460/157.5 + 1840/157.5/2, (1578 - 1760/2)/157.5, 20)   # match crop window
cam.rotation_euler = (0, 0, 0)
for o in bpy.data.objects:
    if o.name.startswith('W_') and 'NOLM' not in o.name: pass
sc.render.filepath = outdir + '/top.png'; bpy.ops.render.render(write_still=True)
# dollhouse perspective from south-west
cam.data.type = 'PERSP'; cam.data.lens = 28
sc.render.resolution_x, sc.render.resolution_y = 1200, 750
for o in bpy.data.objects:
    if o.name.startswith(('W_S_', 'W_W_')): o.hide_render = True
cam.location = (-5.5, -6.5, 9.5)
d = Vector((4.0, 4.5, 0.5)) - cam.location
cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
sc.render.filepath = outdir + '/doll.png'; bpy.ops.render.render(write_still=True)
for o in bpy.data.objects:
    o.hide_render = o.name.startswith(('CEIL', 'ROOF', 'EXT_ground', 'EXT_fence', 'EXT_house', 'W_N_', 'W_E_', 'W_EK_'))
cam.location = (12.5, 13.5, 8.5)
d = Vector((4.0, 4.0, 0.6)) - cam.location
cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
sc.render.filepath = outdir + '/doll2.png'; bpy.ops.render.render(write_still=True)
