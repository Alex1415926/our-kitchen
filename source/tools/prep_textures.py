import glob, numpy as np
from PIL import Image, ImageOps, ImageFilter
A='/home/user/reno3d/assets/acg'; O='/home/user/reno3d/viewer/src/assets/tex'
def f(a, k): 
    g=glob.glob(f'{A}/{a}/*_{k}.jpg'); return g[0] if g else None
def save(im, name, size, q=82):
    im=im.convert('RGB') if im.mode not in ('L',) else im
    im=im.resize((size,size),Image.LANCZOS); im.save(f'{O}/{name}', 'WEBP', quality=q, method=6)
def grade(im, target):
    a=np.asarray(im.convert('RGB')).astype(np.float32)
    m=a.reshape(-1,3).mean(0); t=np.array([int(target[i:i+2],16) for i in (1,3,5)],np.float32)
    # match mean in linear-ish space per channel, keep contrast
    a=np.clip(a*(t/m),0,255); return Image.fromarray(a.astype(np.uint8))
# floor: honey pine like the existing boards
fl=Image.open(f('WoodFloor042','Color')); save(grade(fl,'#c08d5d'),'floor_c.webp',2048,84)
save(Image.open(f('WoodFloor042','NormalGL')),'floor_n.webp',1024,88)
r=Image.open(f('WoodFloor042','Roughness')).convert('L'); r=r.point(lambda v: int(70+v*0.35)); save(r,'floor_r.webp',512)
# benchtops
for key,a,s in [('carrara','Marble019',2048),('calacatta','Onyx015',2048),('statuario','Marble012',2048),('purewhite','Marble025',1024),('crema','Marble020',2048),
                ('travertine','Travertine009',2048),('terrazzo','Terrazzo005',2048),('concrete','Concrete031',1024),('nero','Marble016',2048),('storm','Onyx014',2048),('oak','Wood058',1024),('steel','Metal012',1024)]:
    im=Image.open(f(a,'Color'))
    if key=='concrete': im=grade(im,'#9d9a95')
    if key=='steel': im=ImageOps.grayscale(im).convert('RGB')
    save(im,f'bench_{key}.webp',s,80)
# cabinet veneers (oak / walnut)
save(Image.open(f('Wood094','Color')),'cab_oak.webp',1024); save(Image.open(f('Wood060','Color')),'cab_walnut.webp',1024)
save(Image.open(f('Wood094','Color')),'oak_c.webp',1024); save(Image.open(f('Wood060','Color')),'walnut_c.webp',1024)
# fabrics + rug + deck + grass
for key,a in [('sofa','Fabric036'),('boucle','Fabric045'),('chair','Fabric066'),('rug','Carpet016'),('deck','Planks033B')]:
    im=Image.open(f(a,'Color'))
    if key in ('sofa','boucle','chair'):
        g=ImageOps.grayscale(im); arr=np.asarray(g).astype(np.float32); arr=(arr-arr.mean())*0.8+215; im=Image.fromarray(np.clip(arr,0,255).astype(np.uint8)).convert('RGB')
    save(im,f'{key}_c.webp',1024); save(Image.open(f(a,'NormalGL')),f'{key}_n.webp',1024,88)
save(Image.open(f('Grass004','Color')),'grass_c.webp',1024)
# stair carpet: cream, from the same CC0 carpet scan as the rug with a little less contrast
c=np.asarray(ImageOps.grayscale(Image.open(f('Carpet016','Color')))).astype(np.float32); c=(c-c.mean())*0.7
save(Image.fromarray(np.clip(c[...,None]+np.array([0xe6,0xdc,0xcb],np.float32),0,255).astype(np.uint8)),'carpet_c.webp',512)
# bath / laundry: grey stone (floor tiles with grout every 600 mm when the texture spans 1.2 m; plain for tops), warm timber vanity
g=np.asarray(ImageOps.grayscale(Image.open(f('Marble012','Color'))).resize((1024,1024),Image.LANCZOS)).astype(np.float32)
g=(g-g.mean())*1.35+0x92; st=np.clip(np.stack([g+2,g+1,g-2],-1),0,255).astype(np.uint8)
save(Image.fromarray(st),'stone_c.webp',768,76)
fl=st.copy(); fl[:3,:]=fl[511:514,:]=fl[:,:3]=fl[:,511:514]=(0xa8,0xa6,0xa1)
save(Image.fromarray(fl),'stonefloor_c.webp',768,76)
save(grade(Image.open(f('Wood060','Color')),'#8a5034'),'vanity_c.webp',768,76)
# garden background + small env
bg=Image.open('/home/user/reno3d/assets/hdri/meadow_tonemapped.jpg'); bg.resize((4096,2048),Image.LANCZOS).save(f'{O}/garden_bg.webp','WEBP',quality=80,method=6)
bg.resize((1024,512),Image.LANCZOS).save(f'{O}/garden_env.webp','WEBP',quality=85)
print('ok')
