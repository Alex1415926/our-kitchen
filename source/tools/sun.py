import bpy, json, math
img = bpy.data.images.load('/home/user/reno3d/assets/hdri/meadow_2k.hdr')
w, h = img.size
px = img.pixels[:]
best = (0, 0, 0)
for y in range(h // 2, h):  # upper hemisphere (blender images are bottom-up)
    row = y * w * 4
    for x in range(0, w, 1):
        i = row + x * 4
        lum = px[i] * 0.2126 + px[i + 1] * 0.7152 + px[i + 2] * 0.0722
        if lum > best[0]: best = (lum, x, y)
lum, x, y = best
u = (x + 0.5) / w; v = (y + 0.5) / h
alpha = (-2 * math.pi * u) % (2 * math.pi)
json.dump({'u': u, 'v': v, 'lum': lum, 'blender_rot_z': alpha, 'elev_deg': (v - 0.5) * 180}, open('/home/user/reno3d/out/hdri_rot.json', 'w'))
print('SUN', u, v, lum, alpha, (v - 0.5) * 180)
