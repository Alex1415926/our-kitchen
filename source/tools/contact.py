import sys, json, urllib.request, io, concurrent.futures as cf
from PIL import Image, ImageDraw
out=sys.argv[1]; urls=json.loads(sys.argv[2]); cols=int(sys.argv[3]) if len(sys.argv)>3 else 6
def get(item):
    name,url=item
    try:
        d=urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=30).read(); im=Image.open(io.BytesIO(d)).convert('RGBA'); bg=Image.new('RGBA',im.size,(255,255,255,255)); bg.alpha_composite(im); im=bg.convert('RGB'); im.thumbnail((256,256)); return name,im
    except Exception as e:
        print(name,e); return name,None
with cf.ThreadPoolExecutor(12) as ex: res=list(ex.map(get,urls.items()))
rows=(len(res)+cols-1)//cols; sheet=Image.new('RGB',(cols*260,rows*280),'white'); dr=ImageDraw.Draw(sheet)
for i,(n,im) in enumerate(res):
    x,y=(i%cols)*260,(i//cols)*280
    if im: sheet.paste(im,(x+2,y+2))
    dr.text((x+4,y+262),n[:40],fill='black')
sheet.save(out); print('saved',out,len(res))
