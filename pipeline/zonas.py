import json,os,re
import numpy as np
from PIL import Image,ImageDraw
import sys
DATA=sys.argv[1]
d=json.load(open(DATA))
sc=json.load(open('scales.json'))
M={m['id']:m for m in d['modulos']}
files=os.listdir('planos')
def fileof(pid):
    pres,v=pid.split('-');n=v[1:]
    for f in files:
        if f.startswith('20-'+pres) and re.search(r'(ELEVACION|ALZADO)'+n+r'\.jpg$',f):return f
def topscan(A,x0,x1,ystart,ymin):
    tops=[]
    for x in np.linspace(x0,x1,9)[1:-1].astype(int):
        y=ystart;best=ystart;gap=0;hit=False
        while y>ymin:
            if A[y,x]: best=y;gap=0;hit=True
            else:
                gap+=1
                if gap>(14 if hit else 90):break
            y-=1
        tops.append(best)
    return int(np.median(tops))
out={};os.makedirs('revision',exist_ok=True)
for a in d['areas']:
    for p in a['planos']:
        if not p['hs']:continue
        f=fileof(p['id']);k=200/25.4/sc[f]
        im=Image.open('planos/'+f).convert('RGB');A=(np.asarray(im.convert('L'))<242)
        dr=ImageDraw.Draw(im);boxes=[]
        for h in p['hs']:
            m=M.get(p['id'].split('-')[0]+'-'+h['no'])
            cx=h['x']+h['w']/2;tb=h['y']+h['h']
            tag=[h['x']-14,h['y']-14,h['x']+h['w']+14,tb+14]
            b=tag;kind='tag'
            if m:
                dims=[float(x) for x in re.findall(r'[\d.]+',m['dim'])]
                cod=m['cod'];nom=m['nombre']
                if not dims and 'COLUMNA' in nom:
                    al=re.search(r'(\d+)\s*IN',nom);dims=[700,float(al.group(1))*25.4 if al else 2100,600]
                bot=tb+8
                if 'FI' in cod.split('·')[-1] and len(dims)==2:          # filler vertical
                    W=max(h['w']+20,150*k)
                    b=[cx-W/2,bot-dims[0]*k,cx+W/2,bot];kind='fil'
                elif cod.startswith('CV') and len(dims)>=3:               # panel de terminación lateral
                    W=max(h['w']+20,40)
                    b=[cx-W/2,bot-dims[0]*k,cx+W/2,bot];kind='pan'
                elif len(dims)>=3 and dims[1]>=250 and dims[2]>=250:   # mueble con cuerpo
                    W=max(dims[0]*k,h['w']+20)
                    x0,x1=cx-W/2,cx+W/2
                    top=topscan(A,int(x0),int(x1),int(h['y']-3),int(max(0,h['y']-(dims[1]+500)*k)))
                    top=min(top,bot-dims[1]*k*0.8)
                    b=[x0,top,x1,bot];kind='mod'
                elif dims and dims[0]*k>h['w']+20:                        # tablero horizontal
                    W=dims[0]*k
                    b=[cx-W/2,h['y']-10,cx+W/2,tb+14];kind='tab'
            b=[max(0,b[0]),max(0,b[1]),min(p['w'],b[2]),min(p['h'],b[3])]
            boxes.append({'no':h['no'],'ok':h['ok'],'b':[round(v) for v in b],'kind':kind})
            dr.rectangle(b,outline={'mod':(0,160,255),'tab':(0,200,0),'tag':(255,0,0),'fil':(255,140,0),'pan':(200,0,200)}[kind],width=3)
        im.thumbnail((1400,1400));im.save('revision/'+p['id']+'.jpg')
        out[p['id']]=boxes

from collections import Counter
print(Counter(b['kind'] for v in out.values() for b in v))

# escribir las zonas en los datos de la app
for a in d['areas']:
    for p in a['planos']:
        if p['id'] in out:
            for h_,b in zip(p['hs'],out[p['id']]): h_['b']=b['b']
json.dump(d,open(DATA,'w'),ensure_ascii=False,separators=(',',':'))
print('zonas escritas en',DATA)
