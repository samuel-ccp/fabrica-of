"""Copia los datos de la app a una carpeta plana lista para GitHub Pages (index.html + data.json + imágenes)."""
import json,os,shutil,sys
SRC,DST,TPL=sys.argv[1],sys.argv[2],sys.argv[3]   # salida de build.py, carpeta final, plantilla app/
os.makedirs(DST,exist_ok=True)
d=json.load(open(os.path.join(SRC,'data.json')))
for a in d['areas']:
    for p in a['planos']:
        n=os.path.basename(p['img']);shutil.copy(os.path.join(SRC,p['img']),os.path.join(DST,n));p['img']=n
for m in d['modulos']:
    if m['img']:
        n=os.path.basename(m['img']);shutil.copy(os.path.join(SRC,m['img']),os.path.join(DST,n));m['img']=n
json.dump(d,open(os.path.join(DST,'data.json'),'w'),ensure_ascii=False,separators=(',',':'))
import time
cfg=json.load(open('config.json'));of=cfg['of'];obra=cfg['obra'];ver=time.strftime('%Y%m%d%H%M')
nom=obra.split(' - ')[-1].title()
nareas=len(d['areas'])
rep={'OF869 Casa Begonia':'OF%s %s'%(of,nom),'OF869 · CASA BEGONIA':'OF%s · %s'%(of,nom.upper()),
     'Studio 323 · 11 áreas · Listados 17/11/26':'%s · %d %s · Listados %s'%(obra.split(' - ')[0].title(),nareas,'área' if nareas==1 else 'áreas',cfg['fecha_listados']),
     'OF869 Fábrica':'OF%s Fábrica'%of,'data.json?v=4':'data.json?v='+ver,"of869-v4":'of%s-%s'%(of,ver),'orden 869':'orden '+of}
for f in ('index.html','sw.js','manifest.json','icon.png'):
    src=os.path.join(TPL,f)
    if f.endswith('.png'): shutil.copy(src,os.path.join(DST,f));continue
    t=open(src).read()
    for a,b in rep.items(): t=t.replace(a,b)
    open(os.path.join(DST,f),'w').write(t)
# lista de archivos para uso sin internet
files=sorted(f for f in os.listdir(DST) if f!='sw.js')
sw=open(os.path.join(DST,'sw.js')).read()
import re
sw=re.sub(r"const F=\[.*?\];","const F="+json.dumps(['./']+files)+";",sw,count=1,flags=re.S)
open(os.path.join(DST,'sw.js'),'w').write(sw)
print('app lista en',DST,len(files),'archivos')
