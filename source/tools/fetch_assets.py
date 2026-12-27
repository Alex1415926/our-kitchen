import json, urllib.request, os, zipfile, io, concurrent.futures as cf
UA={'User-Agent':'Mozilla/5.0'}
def get(url): return urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=300).read()
A='/home/user/reno3d/assets'
acg="WoodFloor043 WoodFloor042 Planks033B Marble019 Onyx015 Marble012 Marble025 Marble020 Travertine009 Terrazzo005 Concrete031 Marble016 Onyx014 Wood058 Wood094 Wood060 Fabric045 Fabric036 Fabric066 Carpet016 Fabric062 Metal012 Grass004".split()
def fetch_acg(a):
    d=f'{A}/acg/{a}'
    if os.path.isdir(d) and os.listdir(d): return a+' cached'
    try:
        z=zipfile.ZipFile(io.BytesIO(get(f'https://ambientcg.com/get?file={a}_2K-JPG.zip')))
        os.makedirs(d,exist_ok=True)
        for n in z.namelist():
            if n.endswith('.jpg') and any(k in n for k in ['_Color','_NormalGL','_Roughness','_Metalness','_AmbientOcclusion']):
                open(f'{d}/{n}','wb').write(z.read(n))
        return a+' ok'
    except Exception as e: return a+' ERR '+str(e)
ph="coffee_table_round_01 modern_wooden_cabinet potted_plant_02 potted_plant_04 ceramic_vase_01 ceramic_vase_02 ceramic_vase_03 wooden_bowl_01 modern_ceiling_lamp_01 outdoor_table_chair_set_01 hanging_picture_frame_01 decorative_book_set_01 side_table_01".split()
def fetch_ph(m):
    d=f'{A}/ph/{m}'
    if os.path.isdir(d) and os.listdir(d): return m+' cached'
    try:
        info=json.loads(get(f'https://api.polyhaven.com/files/{m}'))
        g=info['gltf']['1k']['gltf']
        os.makedirs(d,exist_ok=True)
        open(f"{d}/{m}.gltf",'wb').write(get(g['url']))
        for rel,inc in g.get('include',{}).items():
            p=f'{d}/{rel}'; os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'wb').write(get(inc['url']))
        return m+' ok'
    except Exception as e: return m+' ERR '+str(e)
def fetch_hdri(h):
    info=json.loads(get(f'https://api.polyhaven.com/files/{h}'))
    out=[]
    for res,fmt in [('4k','hdr'),('2k','hdr')]:
        u=info['hdri'][res][fmt]['url']; p=f'{A}/hdri/{h}_{res}.{fmt}'
        if not os.path.exists(p): open(p,'wb').write(get(u))
        out.append(p)
    tm=info.get('tonemapped')
    if tm:
        p=f'{A}/hdri/{h}_tonemapped.jpg'
        if not os.path.exists(p): open(p,'wb').write(get(tm['url']))
        out.append(p)
    return h+' '+str(out)
with cf.ThreadPoolExecutor(8) as ex:
    futs=[ex.submit(fetch_acg,a) for a in acg]+[ex.submit(fetch_ph,m) for m in ph]+[ex.submit(fetch_hdri,'meadow')]
    for f in cf.as_completed(futs): print(f.result(),flush=True)
print('DONE')
