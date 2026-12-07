"""Paso 9 — Historial de versiones de la OF dentro de la app.
Uso: python3 historial.py <carpeta app nueva> [<carpeta publicada anterior>]
- Lee la versión publicada anterior (su data.json con el historial) si existe.
- Compara módulo por módulo: agregados, quitados y cambios de medidas, color, piezas, frentes y herrajes.
- Agrega una entrada al historial (versión, fecha y hora de Puerto Rico, resumen de cambios) y la guarda dentro de data.json,
  para que la app la muestre también sin internet.
- Si no hubo ningún cambio contra la versión anterior, no crea versión nueva (mantiene el número y la fecha)."""
import json, os, sys, datetime

NUEVA = sys.argv[1]
ANTERIOR = sys.argv[2] if len(sys.argv) > 2 else None
AUTOR = os.environ.get('OF_AUTOR', '').strip()   # opcional: quién subió el cambio (lo pasa la automatización)

ruta = os.path.join(NUEVA, 'data.json')
d = json.load(open(ruta))

prev = None
if ANTERIOR and os.path.exists(os.path.join(ANTERIOR, 'data.json')):
    prev = json.load(open(os.path.join(ANTERIOR, 'data.json')))
historial = list((prev or {}).get('historial', []))

def firma(m):
    """Lo que importa para fabricar de cada módulo."""
    return {
        'Medidas': m.get('dim'),
        'Color': m.get('color'),
        'Piezas': sorted((p.get('pieza'), p.get('cant'), p.get('color'), p.get('c_largo'), p.get('c_prof')) for p in m.get('piezas', [])),
        'Frentes': sorted((f.get('pieza'), f.get('cant'), f.get('largo'), f.get('alto'), f.get('panel')) for f in m.get('frentes', [])),
        'Herrajes': sorted((h.get('refb') or h.get('refg'), h.get('cb'), h.get('cg')) for h in m.get('hw', [])),
    }

def etiqueta(m):
    return '%s (%s)' % (m['no'], m['nombre'].capitalize())

cambios = []
if prev is None:
    cambios.append('Primera publicación de la OF.')
else:
    a = {m['id']: m for m in prev.get('modulos', [])}
    b = {m['id']: m for m in d.get('modulos', [])}
    nuevos = [b[k] for k in b if k not in a]
    quitados = [a[k] for k in a if k not in b]
    if nuevos:
        cambios.append('Módulos agregados: ' + ', '.join(etiqueta(m) for m in nuevos))
    if quitados:
        cambios.append('Módulos quitados: ' + ', '.join(etiqueta(m) for m in quitados))
    for k in b:
        if k in a:
            fa, fb = firma(a[k]), firma(b[k])
            dif = [campo for campo in fb if fa[campo] != fb[campo]]
            if dif:
                det = ''
                if 'Medidas' in dif:
                    det = ' — medidas %s → %s' % (a[k].get('dim'), b[k].get('dim'))
                cambios.append('Módulo %s: cambió %s%s' % (etiqueta(b[k]), ', '.join(x.lower() for x in dif), det))
    pa = {(x['pres'], p['t']) for x in prev.get('areas', []) for p in x.get('planos', [])}
    pb = {(x['pres'], p['t']) for x in d.get('areas', []) for p in x.get('planos', [])}
    if pb - pa:
        cambios.append('Planos nuevos: ' + ', '.join('%s %s' % x for x in sorted(pb - pa)))
    if pa - pb:
        cambios.append('Planos que ya no están: ' + ', '.join('%s %s' % x for x in sorted(pa - pb)))

# Hora de Puerto Rico (UTC-4, sin horario de verano)
ahora = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) - datetime.timedelta(hours=4)
fecha = ahora.strftime('%d/%m/%y %I:%M %p').replace('AM', 'a.m.').replace('PM', 'p.m.')

if prev is not None and not cambios:
    # Sin cambios reales: se conserva la versión vigente.
    version = prev.get('version', {'n': len(historial) or 1, 'fecha': fecha})
    print('historial: sin cambios contra la versión publicada; se mantiene la versión', version['n'])
else:
    n = (historial[-1]['n'] + 1) if historial else 1
    entrada = {'n': n, 'fecha': fecha, 'cambios': cambios}
    if AUTOR:
        entrada['autor'] = AUTOR
    historial.append(entrada)
    version = {'n': n, 'fecha': fecha}
    print('historial: versión %d · %s' % (n, fecha))
    for c in cambios:
        print('  -', c)

d['version'] = version
d['historial'] = historial
json.dump(d, open(ruta, 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump({'version': version, 'historial': historial}, open(os.path.join(NUEVA, 'historial.json'), 'w'), ensure_ascii=False, indent=1)
