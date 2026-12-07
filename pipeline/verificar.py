# Verificación estándar antes de publicar: cada módulo del listado debe poder tocarse en algún plano.
import json,sys
d=json.load(open(sys.argv[1]))
tot=0;falt=[]
for a in d['areas']:
    hs={h['no'] for p in a['planos'] for h in p['hs'] if h.get('b')}
    for m in d['modulos']:
        if m['pres']!=a['pres'] or m['cod'].startswith('ZOC'):continue
        tot+=1
        if m['no'] not in hs: falt.append((a['nombre'],m['no'],m['nombre'][:45]))
print('módulos con zona tocable: %d de %d'%(tot-len(falt),tot))
for f in falt: print('  sin rótulo en planos:',*f)
