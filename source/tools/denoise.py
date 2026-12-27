import bpy, sys, numpy as np
args = sys.argv[sys.argv.index('--') + 1:]
inp, out_npy = args[0], args[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
img = bpy.data.images.load(inp)
w, h = img.size
sc.render.resolution_x = w; sc.render.resolution_y = h; sc.render.resolution_percentage = 100
sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.device = 'CPU'
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
sc.use_nodes = True
nt = sc.node_tree; nt.nodes.clear()
ni = nt.nodes.new('CompositorNodeImage'); ni.image = img
dn = nt.nodes.new('CompositorNodeDenoise'); dn.prefilter = 'NONE'; dn.use_hdr = True
co = nt.nodes.new('CompositorNodeComposite')
nt.links.new(ni.outputs['Image'], dn.inputs['Image']); nt.links.new(dn.outputs['Image'], co.inputs['Image'])
sc.render.use_compositing = True
sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'
tmp = out_npy + '.exr'
sc.render.filepath = tmp
bpy.ops.render.render(write_still=True)
den = bpy.data.images.load(tmp)
a = np.array(den.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3]
raw = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3]
np.save(out_npy, np.stack([a, raw]))
print('DENOISED', inp, a.mean(), raw.mean())
