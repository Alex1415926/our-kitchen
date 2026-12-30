# denoised float lightmaps (npy from denoise.py) -> sRGB-encoded 8-bit WebP + meta.json scale factors
# Optional env (used for the bath/laundry): LM_SRC = folder with lm_<group>.npy, LM_OUT = output folder,
# LM_WB = group whose average sets the white balance, LM_WBP = its strength (0.8). Defaults are the kitchen's.
import numpy as np, json, sys, os
from PIL import Image
SRC=os.environ.get('LM_SRC','/home/user/reno3d/out')
O=os.environ.get('LM_OUT','/home/user/reno3d/viewer/src/assets/lm'); os.makedirs(O, exist_ok=True)
meta=json.load(open(f'{O}/meta.json')) if os.path.exists(f'{O}/meta.json') else {}
# white balance from the walls/ceiling (like a camera's daylight WB), applied to every group
sh = np.load(f"{SRC}/lm_{os.environ.get('LM_WB','LM_SHELL')}.npy")[0]
m = sh.reshape(-1, 3); m = m[m.max(axis=1) > 1e-4].mean(axis=0)
wb = (m.mean() / m) ** float(os.environ.get('LM_WBP', '0.8'))   # 1.0 = fully neutral walls (bedroom: garden-green light)
print('white balance', m, wb)
for g in sys.argv[1:]:
    den, raw = np.load(f'{SRC}/lm_{g}.npy')
    a = np.maximum(den, 0) * wb[None, None, :]
    mx = a.max(axis=2); v = mx[mx > 1e-5]
    s = float(np.percentile(v, 99.8)) * 1.05
    x = np.clip(a / s, 0, 1)
    x = np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)
    im = Image.fromarray((x * 255 + 0.5).astype(np.uint8))
    im.save(f'{O}/{g}.webp', 'WEBP', quality=90, method=6)
    meta[g] = s
    print(g, 'scale', s, 'size', os.path.getsize(f'{O}/{g}.webp'))
hr=json.load(open('/home/user/reno3d/out/hdri_rot.json')); meta['hdri_u']=hr['u']; meta['wb']=wb.tolist(); meta.setdefault('exposure', 2.6)
json.dump(meta, open(f'{O}/meta.json','w'), indent=1)
