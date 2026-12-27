import sys,json,os
from concurrent.futures import ThreadPoolExecutor
S,W,*SETS=sys.argv[1:];sys.path.insert(0,W);import showpieces
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
N={'ghost':('Ticker-tape','In the hair behind her ear'),'gate':('The garden gate','At the top of her hair'),'morning':('Good morning, beings','In the sky, top right'),'departures':('Departures','In the sky, lower right'),
'freckles':('The sun’s footnotes','On her freckles'),'room':('The room that grows','On her cheek, by the jaw'),'shimmer':('It waves back','In her near eye'),'horizon':('Tomorrow, peeking','In her far eye'),
'laugh':('Margin blown','In the middle of her laugh'),'integers':('Meeting the integers','On the tip of her tongue'),'santa':('Zero-knowledge affection','In the pink triangle'),'shrimple':('It’s shrimple, really','In the corner of the triangle')}
P=showpieces.load(W+'/showpieces.txt');out=[]
order=['ghost','gate','morning','departures','freckles','room','shimmer','horizon','laugh','integers','shrimple','santa']
for k in order:
    p=P[k];out.append(dict(id=k,name=N[k][0],where=N[k][1],x=p['x'],y=p['y'],w=round(p['cols']*p['size']*.602,1),h=round(p['rows']*p['size']*1.22,1),text='\n'.join(p['lines'])))
h=open(S+'/page.html',encoding='utf-8').read().replace('/*PIECES*/',json.dumps(out,ensure_ascii=False,indent=1).replace('<','\\u003c'))
open(S+'/site/index.html','w',encoding='utf-8').write(h)
jobs=[]
for src,folder in [x.split('=') for x in SETS]:
    os.makedirs(f'{S}/site/{folder}',exist_ok=True);im=Image.open(f'{S}/{src}').convert('RGB')
    for l in range(4,-1,-1):
        n=12000>>(4-l)
        if im.width!=n: im=im.resize((n,n),Image.LANCZOS)
        for x in range(n//1500 or 1):
            for y in range(n//1500 or 1): jobs.append((im,(x*1500,y*1500,min(n,x*1500+1500),min(n,y*1500+1500)),f'{S}/site/{folder}/{l}_{x}_{y}.jpg'))
def go(j): j[0].crop(j[1]).save(j[2],quality=78)
with ThreadPoolExecutor(4) as e: list(e.map(go,jobs))
print(len(jobs),'tiles',round(sum(os.path.getsize(j[2]) for j in jobs)/2**20,1),'MB')
