"""Paso 10 — Publica una OF dentro del sitio único de la fábrica.
Uso: python3 publicar.py <carpeta de trabajo de la OF> <carpeta del sitio (docs)>
  ej.: python3 pipeline/publicar.py trabajo/of873 docs

Estructura del sitio (un solo repositorio, una sola dirección para la fábrica):
  docs/index.html      página principal con todas las OF (se copia de portal/)
  docs/ofs.json        lista de OF que lee la página principal
  docs/ofNNN/          app de cada OF (index.html + data.json + imágenes)
  docs/ofNNN/archivo/  PDF de fábrica de esa OF

Si la OF ya estaba publicada, compara contra esa versión y agrega la entrada al historial
(versión nueva solo si algo cambió)."""
import json, os, sys, shutil, subprocess, datetime, glob

W, DOCS = sys.argv[1], sys.argv[2]
K = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(K)

cfg = json.load(open(os.path.join(W, 'config.json')))
of = str(cfg['of'])
carpeta = 'of' + of
destino = os.path.join(DOCS, carpeta)
app = os.path.join(W, 'app')

# 1. Historial contra lo publicado (si existe)
env = dict(os.environ)
subprocess.run([sys.executable, os.path.join(K, 'historial.py'), app] + ([destino] if os.path.isdir(destino) else []), check=True, env=env)

# 2. Reemplazar la carpeta publicada de esta OF
tmp = destino + '.nuevo'
shutil.rmtree(tmp, ignore_errors=True)
shutil.copytree(app, tmp)
pdfs = glob.glob(os.path.join(W, '*.pdf'))
if pdfs:
    os.makedirs(os.path.join(tmp, 'archivo'), exist_ok=True)
    for p in pdfs:
        shutil.copy(p, os.path.join(tmp, 'archivo', os.path.basename(p)))
shutil.rmtree(destino, ignore_errors=True)
os.rename(tmp, destino)

# 3. Página principal y lista de OF
os.makedirs(DOCS, exist_ok=True)
shutil.copy(os.path.join(RAIZ, 'portal', 'index.html'), os.path.join(DOCS, 'index.html'))
if os.path.exists(os.path.join(RAIZ, 'app', 'icon.png')):
    shutil.copy(os.path.join(RAIZ, 'app', 'icon.png'), os.path.join(DOCS, 'icon.png'))
open(os.path.join(DOCS, '.nojekyll'), 'w').close()

lista_p = os.path.join(DOCS, 'ofs.json')
lista = json.load(open(lista_p)) if os.path.exists(lista_p) else {'ofs': []}
d = json.load(open(os.path.join(destino, 'data.json')))
ahora = datetime.datetime.now(datetime.timezone.utc)
pr = ahora - datetime.timedelta(hours=4)
cambio = not any(o['of'] == of and o.get('version') == d['version']['n'] for o in lista['ofs'])
previa = next((o for o in lista['ofs'] if o['of'] == of), None)
fila = {
    'of': of,
    'obra': cfg['obra'],
    'carpeta': carpeta,
    'areas': len(d['areas']),
    'modulos': len(d['modulos']),
    'alertas': sum(1 for a in d.get('alertas', []) if a.get('nivel') in ('A', 'B')),
    # Por área, para que la fábrica sepa dónde está cada número (una OF puede repetir números en áreas distintas)
    'no_fabricar': [(('%s: ' % next((x['nombre'] for x in d['areas'] if x['pres'] == al['pres']), al['pres'])) if len(d['areas']) > 1 else '') +
                    ', '.join(__import__('re').findall(r'\d+', al.get('modulo', '')))
                    for al in d.get('alertas', []) if al.get('nivel') == 'A'],
    'version': d['version']['n'],
    'fecha': d['version']['fecha'],
    'ts': int(ahora.timestamp() * 1000) if cambio else (previa or {}).get('ts', int(ahora.timestamp() * 1000)),
}
lista['ofs'] = [o for o in lista['ofs'] if o['of'] != of] + [fila]
lista['actualizado'] = pr.strftime('%d/%m/%y %I:%M %p').replace('AM', 'a.m.').replace('PM', 'p.m.')
json.dump(lista, open(lista_p, 'w'), ensure_ascii=False, indent=1)
if fila['no_fabricar']:
    # Aviso para la automatización (n8n / GitHub): diseño tiene que corregir antes de fabricar.
    json.dump({'of': of, 'obra': cfg['obra'], 'no_fabricar': fila['no_fabricar'], 'version': fila['version'], 'enlace': carpeta + '/'},
              open(os.path.join(W, 'aviso_diseno.json'), 'w'), ensure_ascii=False, indent=1)
    print('AVISO A DISEÑO: OF%s tiene muebles en el plano que no están en los listados: %s' % (of, ' · '.join(fila['no_fabricar'])))
print('publicada OF%s en %s/ (versión %s) · %d OF en la página principal' % (of, destino, fila['version'], len(lista['ofs'])))
