"""Genera config.json automáticamente (si no existe) a partir del nombre de la carpeta, los planos y los listados.
Uso: python3 auto_config.py "<nombre de la carpeta de la OF>"   (correr después de parse.py)
- of / obra: del nombre de la carpeta, ej. "OF869 CASABEGONIA - STUDIO 323".
- refmap: empareja la 'Referencia' de cada página del ensamble (G) con el área del plano (nombre del archivo) por parecido.
Si alguna referencia no se puede emparejar con seguridad, termina con error y lista lo que falta (para completarlo a mano)."""
import json,os,re,sys,difflib,datetime
name=os.path.basename(sys.argv[1].rstrip('/'))
m=re.match(r'OF\s*(\d+)\s*(.*)',name,re.I)
of=m.group(1) if m else name
resto=m.group(2).strip() if m else ''
parts=[p.strip() for p in resto.split(' - ')]
obra=(parts[-1]+' - '+parts[0]) if len(parts)>1 else resto
areas={}
for f in os.listdir('planos'):
    mm=re.match(r'(\d{2}-\d{5}) (.+?) - ',f)
    if mm: areas[mm.group(1)]=mm.group(2)
d=json.load(open('data.json'))
refs=sorted({g['ref'] for g in d['g'] if g.get('ref')})
norm=lambda s:re.sub(r'[^A-Z0-9]','',s.upper().replace('Ñ','N'))
refmap={};dudosos=[];sin_plano={}
# OF sin planos (p. ej. repisas o exhibidores): si el despiece trae un solo presupuesto, todas las
# referencias del ensamble van a ese presupuesto y el área toma el nombre de la referencia.
pres_b=sorted({m['pres'] for m in d['b'] if m.get('pres')})
if not areas and len(pres_b)==1:
    for r in refs: refmap[r]=pres_b[0]
    sin_plano[pres_b[0]]=refs[0] if refs else 'Presupuesto '+pres_b[0]
    refs=[]
for r in refs:
    sc=sorted(((difflib.SequenceMatcher(None,norm(r),norm(n)).ratio(),p) for p,n in areas.items()),reverse=True)
    if sc and sc[0][0]>=0.6 and (len(sc)==1 or sc[0][0]-sc[1][0]>=0.1): refmap[r]=sc[0][1]
    else: dudosos.append((r,[(areas[p],round(s,2)) for s,p in sc[:3]]))
cfg={'of':of,'obra':obra,'fecha_listados':datetime.date.today().strftime('%d/%m/%y'),'refmap':refmap}
if sin_plano: cfg['areas_sin_plano']=sin_plano
if os.path.exists('config.json'): print('config.json ya existe; no se toca');sys.exit(0)
json.dump(cfg,open('config.json','w'),ensure_ascii=False,indent=1)
print(json.dumps(cfg,ensure_ascii=False,indent=1))
if dudosos:
    print('REFERENCIAS SIN EMPAREJAR (completar refmap en config.json):');[print(' ',r,'->',c) for r,c in dudosos];sys.exit(2)
