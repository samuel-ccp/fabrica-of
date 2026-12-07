"""Archivo de fábrica de una OF (varias áreas/presupuestos): planos + despiece B + ensamble G, y datos para la app.
Uso: python3 build.py data.json "OFxxx - Archivo de fabrica.pdf" app_out   (lee config.json)"""
import json, os, re, sys, shutil
from collections import OrderedDict, defaultdict
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Table, TableStyle,
                                Spacer, Image, PageBreak, KeepTogether, CondPageBreak)
from reportlab.platypus.flowables import Flowable
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image as PI

DATA, OUT, APP = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else None)
PLANDIR = 'planos'
CFG = json.load(open('config.json'))
OF, OBRA, FECHA_L = CFG['of'], CFG['obra'], CFG['fecha_listados']
D = '/usr/share/fonts/truetype/dejavu/'
pdfmetrics.registerFont(TTFont('F', D + 'DejaVuSansCondensed.ttf'))
pdfmetrics.registerFont(TTFont('FB', D + 'DejaVuSansCondensed-Bold.ttf'))
INK = colors.HexColor('#1d2330'); MUTE = colors.HexColor('#6b7280'); LINE = colors.HexColor('#c9ced6')
HEAD = colors.HexColor('#e8ebf0'); BAND = colors.HexColor('#2f3a4f'); ALT = colors.HexColor('#f6f7f9')
GOOD = colors.HexColor('#1f7a3a'); WARN = colors.HexColor('#a15c00'); BAD = colors.HexColor('#b42318')
WARNBG = colors.HexColor('#fff4e0'); BADBG = colors.HexColor('#fde8e7'); BLUEBG = colors.HexColor('#e8f0fb')
st = lambda name, **k: ParagraphStyle(name, fontName=k.pop('fn', 'F'), fontSize=k.pop('fs', 7.5),
                                      leading=k.pop('ld', 9), textColor=k.pop('tc', INK), **k)
P = st('p'); SM = st('sm', fs=6.5, ld=7.8); SMM = st('smm', fs=6.5, ld=7.8, tc=MUTE)
H1 = st('h1', fn='FB', fs=16, ld=19); H2 = st('h2', fn='FB', fs=10.5, ld=13, spaceBefore=6, spaceAfter=3)
H3n = st('h3n', fn='FB', fs=8.5, ld=10.5); H3 = st('h3', fn='FB', fs=8.5, ld=10.5, spaceBefore=5, spaceAfter=2, keepWithNext=1)
CELL = st('c', fs=6.8, ld=8); CELLB = st('cb', fn='FB', fs=6.8, ld=8); CELLH = st('ch', fn='FB', fs=6.3, ld=7.4)
HA = st('ha', fn='FB', fs=20, ld=24, tc=colors.white)

d = json.load(open(DATA)); B, G = d['b'], d['g']
tags_ocr = json.load(open('tags.json'))

def fmt(v):
    v = float(v); return str(int(v)) if v == int(v) else ('%.1f' % v).replace('.', ',')
gnum = lambda x: x.replace('.', '').replace(',', '.')
norm_dim = lambda s: re.sub(r'\s+', '', s)

# ---------- áreas (presupuestos) desde los nombres de los planos
plans = sorted(f[:-4] for f in os.listdir(PLANDIR) if f.endswith('.jpg'))
AREAS = OrderedDict()
for f in plans:
    m = re.match(r'(\d{2}-\d{5}) (.+?) - (.+)$', f)
    a = AREAS.setdefault(m.group(1), {'pres': m.group(1), 'nombre': m.group(2), 'planos': []})
    kind = m.group(3)
    a['planos'].append({'file': f, 'kind': kind})
for _p, _n in CFG.get('areas_sin_plano', {}).items():   # OF sin planos: el área existe igual (Módulos, Revisar, Materiales)
    AREAS.setdefault(_p, {'pres': _p, 'nombre': _n, 'planos': []})
_pres = sorted(AREAS)
RANGO_PRES = ('presupuesto ' + _pres[0]) if len(_pres) == 1 else ('presupuestos %s a %s' % (_pres[0], _pres[-1])) if _pres else 'sin presupuesto'
def _paginas(pdf):
    import subprocess
    try:
        out = subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout
        return int(re.search(r'Pages:\s+(\d+)', out).group(1))
    except Exception:
        return 0
PAG_B, PAG_G = _paginas('src/B.pdf'), _paginas('src/G.pdf')
def plan_order(k):
    return (0, 0) if k == 'PLANTA' else (1, int(re.sub(r'\D', '', k) or 0))
for a in AREAS.values():
    a['planos'].sort(key=lambda p: plan_order(p['kind']))
    for p in a['planos']:
        k = p['kind']; n = re.sub(r'\D', '', k)
        p['titulo'] = 'Planta' if k == 'PLANTA' else (('Alzado ' if k.startswith('ALZADO') else 'Elevación ') + n)
        p['id'] = (a['pres'][-5:] + '-' + ('planta' if k == 'PLANTA' else ('e' + n))).lower()
        p['tags'] = []
REFMAP = CFG['refmap']  # 'Referencia' del listado G -> presupuesto (área). Ver README.
for g in G:
    g['pres'] = REFMAP[g['ref']]
# páginas de continuación del ensamble (sin número ni nombre): se unen a la página anterior de la misma área
G2 = []
for g in G:
    if not g['no'] and not g['nombre'] and G2 and G2[-1]['pres'] == g['pres']:
        prev = G2[-1]
        for grp in g['grupos']:
            ex = next((x for x in prev['grupos'] if x['grupo'] == grp['grupo']), None)
            if ex: ex['items'] += grp['items']
            else: prev['grupos'].append(grp)
        prev.setdefault('extra_pags', []).append(g['pag_g']); continue
    G2.append(g)
G = G2

# ---------- limpiar B
for m in B:
    for h in m['herrajes']:
        mc = re.fullmatch(r'(\d+)\s+(.+)', h['cant'])
        if mc: h['cant'] = mc.group(1); h['color'] = (mc.group(2) + ' ' + h['color']).strip()
        parts = h['color'].split()
        if len(parts) > 1 and parts[-1].isdigit() and not h['largo']:
            h['largo'] = parts[-1]; h['color'] = ' '.join(parts[:-1])
# juntar tramos de zócalo con el mismo número
merged = OrderedDict()
for m in B:
    key = (m['pres'], m['no'], m['cod2'])
    if m['cod1'].startswith('ZOC') and key in merged:
        z = merged[key]; z['herrajes'] += m['herrajes']; z['pag_b'] += m['pag_b']; z['_dims'].append(m['dim']); continue
    m['_dims'] = [m['dim']]; merged[key] = m
B = list(merged.values())
for m in B:
    if len(m['_dims']) > 1:
        tot = sum(float(x) for x in m['_dims'] if re.fullmatch(r'[\d.]+', x))
        m['dim'] = '%d tramos · total %s mm' % (len(m['_dims']), fmt(tot))
    m['id'] = m['pres'][-5:] + '-' + m['no']

# ---------- emparejar ensamble con despiece por presupuesto + número
byid = {m['id']: m for m in B}
for m in B: m['g'] = None
g_sin = []
for g in G:
    m = byid.get(g['pres'][-5:] + '-' + str(g['no'])) if g['no'] else None
    if m and norm_dim(g['dim']) != norm_dim(m['dim']) and g['dim'] and m['dim'] and not m['cod1'].startswith('ZOC'):
        # número igual pero medidas distintas: buscar por medidas dentro del área
        alt = [x for x in B if x['pres'] == g['pres'] and norm_dim(x['dim']) == norm_dim(g['dim']) and not x['g']]
        m = alt[0] if alt else m
    if not m:
        alt = [x for x in B if x['pres'] == g['pres'] and norm_dim(x['dim']) == norm_dim(g['dim']) and not x['g']]
        m = alt[0] if alt else None
    if m and not m['g']:
        m['g'] = g
    else:
        g_sin.append(g)

CAT = {'BIS': 'BISAGRAS', 'ESP': 'AMORTIGUADORES', 'GC': 'GUIAS DE CAJON', 'PAT': 'PATAS',
       'PERF': 'PERFILES Y ZÓCALOS', 'TOR': 'TORNILLERIA', 'PFRE': 'PISO FREGADERO'}
alerts = []  # (nivel, pres, modulos, texto)

def merge_hw(m):
    rows, gitems = [], []
    if m['g']:
        for grp in m['g']['grupos']:
            for it in grp['items']:
                gitems.append(dict(it, grupo=grp['grupo'], used=False))
    for h in m['herrajes']:
        pre, suf = h['ref'].split('/', 1)
        match = next((gi for gi in gitems if not gi['used'] and gi['ref'] == suf), None) or \
            next((gi for gi in gitems if not gi['used'] and suf.startswith(gi['ref']) and len(gi['ref']) >= 4), None)
        r = {'cat': CAT.get(pre, pre), 'refb': h['ref'], 'refg': '', 'desc': h['desc'], 'cb': h['cant'], 'cg': '',
             'color': h['color'], 'medb': h['largo'], 'medg': '', 'estado': 'solo_b'}
        if match:
            match['used'] = True
            r.update(cat=match['grupo'], refg=match['ref'], cg=fmt(gnum(match['cant'])), medg=match['medida'])
            r['estado'] = 'codigo' if match['ref'] != suf else ('cant' if float(gnum(match['cant'])) != float(h['cant']) else 'ok')
            if r['estado'] == 'cant':
                alerts.append(('B', m['pres'], m['no'], f"{h['ref']}: despiece {h['cant']} ud. vs ensamble {r['cg']} ud."))
        rows.append(r)
    for gi in gitems:
        if not gi['used']:
            rows.append({'cat': gi['grupo'], 'refb': '', 'refg': gi['ref'], 'desc': gi['desc'], 'cb': '', 'cg': fmt(gnum(gi['cant'])),
                         'color': '', 'medb': '', 'medg': gi['medida'], 'estado': 'solo_g'})
    order = ['BISAGRAS', 'AMORTIGUADORES', 'GUIAS DE CAJON', 'PATAS', 'SOPORTES DE ENTREPANO', 'TORNILLERIA', 'PERFILES Y ZÓCALOS',
             'PISO FREGADERO', 'PANELES TERMINACION', 'COSTADOS VISTOS COCINAS']
    rows.sort(key=lambda r: order.index(r['cat']) if r['cat'] in order else 99)
    return rows

def gdims(txt):
    return [float(x.replace('.', '').replace(',', '.')) for x in re.findall(r'[\d\.]+,\d', txt)]

def link_panels(m):
    for r in m['hw']:
        if r['estado'] != 'solo_g' or r['cat'] not in ('PANELES TERMINACION', 'COSTADOS VISTOS COCINAS'): continue
        gd = gdims(r['medg'])
        if len(gd) < 2: continue
        if r['cat'] == 'PANELES TERMINACION' and m['piezas']:
            p = m['piezas'][0]; L, A, q = float(p['c_largo']), float(p['c_prof']), p['cant']
            r.update(refb=p['ref'], cb=q, medb='%s × %s × %s' % (p['c_largo'], p['c_prof'], p['esp'].split('.')[0]))
            same = {round(gd[0]), round(gd[1])} == {L, A} and float(q) == float(r['cg'])
            r['estado'] = 'pieza_ok' if same else 'pieza_dif'
            if not same: r['nota'] = 'ensamble %s×%s vs despiece %s×%s' % (fmt(gd[0]), fmt(gd[1]), fmt(L), fmt(A))
        elif r['cat'] == 'COSTADOS VISTOS COCINAS' and m['frentes']:
            f = m['frentes'][0]; L, A, q = float(f['largo']), float(f['alto']), f['cant']
            r.update(refb=f['ref'], cb=q, medb='%s × %s' % (f['largo'], f['alto']))
            dl, da = round(gd[0] - L, 1), round(gd[1] - A, 1)
            r['nota'] = 'frente %s mm menor en largo y %s en alto' % (fmt(dl), fmt(da)) if (dl or da) else ''
            r['estado'] = 'pieza_ok' if not (dl or da) and float(q) == float(r['cg']) else 'pieza_dif'

for m in B:
    m['hw'] = merge_hw(m); link_panels(m)

# ---------- etiquetas de los planos (lectura automática de los [números])
for a in AREAS.values():
    nums = {m['no'] for m in B if m['pres'] == a['pres']}
    for p in a['planos']:
        raw = [dict(t) for t in tags_ocr.get(p['file'], [])]
        for t in raw:  # lecturas como "[113]" por "[13]" o "[194]" por "[19]"/"[14]"
            if t['no'] not in nums and len(t['no']) == 3:
                for c in (t['no'][1:], t['no'][:2], t['no'][0] + t['no'][2]):
                    if c in nums: t['no'] = c; t['conf'] -= 20; break
        # agrupar lecturas del mismo rótulo (cajas que se tocan) y quedarse con la mejor
        clusters = []
        for t in sorted(raw, key=lambda t: -t['conf']):
            cx, cy = t['x'] + t['w'] / 2, t['y'] + t['h'] / 2
            # Dos números distintos que existen en el listado son dos rótulos reales aunque estén pegados
            # (OF869 Armario Zapatero: [18][14]); no se juntan.
            hit = next((c for c in clusters if abs(c['cx'] - cx) < 35 and abs(c['cy'] - cy) < 25
                        and not (c['t']['no'] != t['no'] and c['t']['no'] in nums and t['no'] in nums)), None)
            if hit:
                if hit['t']['no'] not in nums and t['no'] in nums: hit['t'] = t
                continue
            clusters.append({'cx': cx, 'cy': cy, 't': t})
        seen = set()
        for c in clusters:
            t = c['t']
            if (t['no'], round(t['x'] / 60), round(t['y'] / 60)) in seen: continue
            seen.add((t['no'], round(t['x'] / 60), round(t['y'] / 60)))
            p['tags'].append(dict(t, ok=t['no'] in nums))
for m in B:
    m['ubic'] = [p['titulo'] for p in AREAS[m['pres']]['planos'] if any(t['no'] == m['no'] for t in p['tags'])]

# ---------- revisiones automáticas
def sig(m):
    return tuple(sorted((p['ref'], p['pieza'], p['cant'], p['c_largo'], p['c_prof']) for p in m['piezas'])) + \
        tuple(sorted((f['ref'], f['cant'], f['largo'], f['alto']) for f in m['frentes'])) + \
        tuple(sorted((h['ref'], h['cant']) for h in m['herrajes']))
for a in AREAS.values():
    pres = a['pres']; ms = [m for m in B if m['pres'] == pres]
    nums = {m['no'] for m in ms}
    falt = sorted({t['no'] for p in a['planos'] for t in p['tags'] if not t['ok']}, key=int)
    if falt:
        alerts.append(('A', pres, ' · '.join(falt), 'NO FABRICAR hasta que diseño confirme: tienen número en los planos pero no aparecen en los listados de esta área (no tienen despiece ni herrajes). Puede ser una pieza repetida agrupada bajo otro número o puede faltar en los listados.'))
    sin_plano = [m['no'] for m in ms if not m['ubic'] and not m['cod1'].startswith('ZOC')]
    if sin_plano:
        alerts.append(('I', pres, ' · '.join(sorted(set(sin_plano), key=int)), 'La lectura automática de los planos no encontró estos números. Pueden estar en el plano con un rótulo poco legible, o el plano no los numera; búscalos en el listado de módulos del área.'))
    sin_g = [m['no'] for m in ms if not m['g'] and not m['cod1'].startswith('ZOC')]
    if sin_g:
        alerts.append(('R', pres, ' · '.join(sorted(set(sin_g), key=int)), 'Solo están en el despiece: no tienen página en el listado de ensamble.'))
    grp = defaultdict(list)
    for m in ms:
        if not m['cod1'].startswith('ZOC'): grp[(m['nombre'], norm_dim(m['dim']))].append(m)
    for (nom, dim), lst in grp.items():
        if len(lst) > 1 and len({sig(x) for x in lst}) > 1:
            base = lst[0]
            for x in lst[1:]:
                if sig(x) == sig(base): continue
                pa = {(p['ref'], p['pieza']) for p in base['piezas']}; pb = {(p['ref'], p['pieza']) for p in x['piezas']}
                ha = {h['ref'] for h in base['herrajes']}; hb = {h['ref'] for h in x['herrajes']}
                det = []
                if pa - pb: det.append('al %s le falta: %s' % (x['no'], ', '.join(sorted(n for _, n in pa - pb))))
                if pb - pa: det.append('al %s le falta: %s' % (base['no'], ', '.join(sorted(n for _, n in pb - pa))))
                if ha - hb: det.append('herrajes solo en %s: %s' % (base['no'], ', '.join(sorted(ha - hb))))
                if hb - ha: det.append('herrajes solo en %s: %s' % (x['no'], ', '.join(sorted(hb - ha))))
                if not det: det.append('cambian cantidades o medidas de algunas piezas')
                alerts.append(('R', pres, base['no'] + ' · ' + x['no'], '"%s" (%s): mismo nombre y medidas pero distinto contenido; confirmar que sea intencional — %s.' % (nom.title(), base['dim'], '; '.join(det))))
    cods = sorted({(r['refb'], r['refg']) for m in ms for r in m['hw'] if r['estado'] == 'codigo'})
    if cods:
        alerts.append(('I', pres, ' · '.join(sorted({m['no'] for m in ms for r in m['hw'] if r['estado'] == 'codigo'}, key=int)),
                       'Códigos distintos entre listados: ' + ', '.join('%s ↔ %s' % c for c in cods) + '.'))
for g in g_sin:
    alerts.append(('A', g['pres'], str(g['no'] or '—'), 'Página %d del ensamble sin módulo correspondiente en el despiece.' % g['pag_g']))
LV = {'A': ('Acción', BAD, BADBG), 'B': ('Diferencia', BAD, BADBG), 'R': ('Revisar', WARN, WARNBG), 'I': ('Info', BAND, BLUEBG)}
alerts.sort(key=lambda a: (list(AREAS).index(a[1]), 'ABRI'.index(a[0])))
mod_alerts = defaultdict(list)
for lv, pres, mo, tx in alerts:
    for no in re.findall(r'\d+', mo):
        mod_alerts[pres[-5:] + '-' + no].append((lv, tx))

# ---------- documento
class Bookmark(Flowable):
    def __init__(self, title, level=0): super().__init__(); self.title = title; self.level = level
    def wrap(self, *a): return (0, 0)
    def draw(self):
        k = 'k%d' % id(self); self.canv.bookmarkPage(k); self.canv.addOutlineEntry(self.title, k, level=self.level)

class Doc(BaseDocTemplate):
    def __init__(self, fn):
        super().__init__(fn, pagesize=landscape(letter), leftMargin=0.45 * inch, rightMargin=0.45 * inch, topMargin=0.78 * inch,
                         bottomMargin=0.5 * inch, title='OF%s %s — Archivo de fábrica' % (OF, OBRA), author='Propuesta')
        f = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id='f', leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        self.addPageTemplates([PageTemplate(id='p', frames=[f], onPage=self.deco)])
    def deco(self, c, doc):
        W, H = landscape(letter); c.saveState()
        if os.path.exists('logo.jpg'):
            c.drawImage('logo.jpg', W - 0.45 * inch - 1.25 * inch, H - 0.62 * inch, width=1.25 * inch, height=1.25 * inch * 454 / 758, preserveAspectRatio=True, mask='auto')
        c.setFont('FB', 11); c.setFillColor(INK); c.drawString(0.45 * inch, H - 0.42 * inch, 'ARCHIVO DE FÁBRICA — OF%s %s' % (OF, OBRA))
        c.setFont('F', 7.5); c.setFillColor(MUTE)
        c.drawString(0.45 * inch, H - 0.58 * inch, 'Orden de fabricación %s · %d %s (%s) · Listados %s' % (OF, len(AREAS), 'área' if len(AREAS) == 1 else 'áreas', RANGO_PRES, FECHA_L))
        c.setStrokeColor(BAND); c.setLineWidth(1.2); c.line(0.45 * inch, H - 0.66 * inch, W - 0.45 * inch, H - 0.66 * inch)
        c.setFont('F', 6.5); c.setFillColor(MUTE)
        c.drawString(0.45 * inch, 0.3 * inch, 'Fuentes: Listado B – Despiece (%d pág.), Listado G – Ensamble (%d pág.) y %d planos · B = despiece, G = ensamble' % (PAG_B, PAG_G, len(plans)))
        c.drawRightString(W - 0.45 * inch, 0.3 * inch, 'Pág. %d' % doc.page); c.restoreState()

doc = Doc(OUT); FW = doc.width

def tbl(data, widths, head_rows=1, zebra=True, extra=None, font=6.8, title=None):
    if title:
        data = [[Paragraph(title, H3n)] + [''] * (len(widths) - 1)] + data; head_rows += 1
    t = Table(data, colWidths=widths, repeatRows=head_rows)
    s = [('FONT', (0, 0), (-1, -1), 'F', font), ('FONT', (0, 0), (-1, head_rows - 1), 'FB', 6.3),
         ('BACKGROUND', (0, 0), (-1, head_rows - 1), HEAD), ('TEXTCOLOR', (0, 0), (-1, -1), INK),
         ('GRID', (0, 0), (-1, -1), 0.35, LINE), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
         ('TOPPADDING', (0, 0), (-1, -1), 1.2), ('BOTTOMPADDING', (0, 0), (-1, -1), 1.2),
         ('LEFTPADDING', (0, 0), (-1, -1), 2.5), ('RIGHTPADDING', (0, 0), (-1, -1), 2.5)]
    if title:
        s[1:3] = [('FONT', (0, 1), (-1, head_rows - 1), 'FB', 6.3), ('BACKGROUND', (0, 1), (-1, head_rows - 1), HEAD)]
        s[4] = ('GRID', (0, 1), (-1, -1), 0.35, LINE)
        s += [('SPAN', (0, 0), (-1, 0)), ('BACKGROUND', (0, 0), (-1, 0), colors.white), ('BOTTOMPADDING', (0, 0), (-1, 0), 2),
              ('TOPPADDING', (0, 0), (-1, 0), 6), ('LEFTPADDING', (0, 0), (-1, 0), 1)]
    if zebra:
        for i in range(head_rows, len(data)):
            if (i - head_rows) % 2: s.append(('BACKGROUND', (0, i), (-1, i), ALT))
    if extra: s += extra
    t.setStyle(TableStyle(s)); return t

C = lambda x: Paragraph(str(x), CELL); CB = lambda x: Paragraph(str(x), CELLB); CH = lambda x: Paragraph(str(x), CELLH)
X = lambda v: '●' if v else ''
EST = {'pieza_ok': ('✔ misma pieza', GOOD), 'pieza_dif': ('≈ ver nota', WARN), 'ok': ('✔', GOOD), 'codigo': ('≈ código', WARN),
       'solo_b': ('Solo B', BAND), 'solo_g': ('Solo G', BAND), 'cant': ('✖ cant.', BAD)}
hexc = lambda c: c.hexval().replace('0x', '#')
def alert_rows(items):
    rows, ex = [], []
    for i, (lv, mo, tx) in enumerate(items):
        name, fg, bg = LV[lv]
        rows.append([Paragraph('<font color="%s">●</font> <b>%s</b>' % (hexc(fg), name), CELL), CB(mo), C(tx)]); ex.append(('BACKGROUND', (0, i + 1), (0, i + 1), bg))
    return rows, ex

story = []
story.append(Paragraph('OF%s · %s — Archivo de fábrica' % (OF, OBRA), H1)); story.append(Spacer(1, 4))
story.append(Paragraph('Une por área los planos, el <b>Listado B – Despiece</b> y el <b>Listado G – Ensamble</b>. Cada área abre con sus puntos a revisar y sus planos, y sigue con una hoja por módulo con su dibujo, frentes, despiece y herrajes cruzados entre los dos listados. No se eliminó ningún dato.', P))
story.append(Paragraph('Índice de áreas', H2))
ix = [[CH(x) for x in ['Presupuesto', 'Área', 'Planos', 'Módulos', 'Con dibujo', 'Puntos a revisar']]]
for a in AREAS.values():
    ms = [m for m in B if m['pres'] == a['pres']]; al = [x for x in alerts if x[1] == a['pres']]
    ix.append([CB(a['pres']), C(a['nombre']), C(', '.join(p['titulo'] for p in a['planos'])), C(len(ms)), C(sum(1 for m in ms if m['g'])),
               Paragraph(' '.join('<font color="%s">●</font>' % hexc(LV[x[0]][1]) for x in al) or '—', CELL)])
story.append(tbl(ix, [1.0 * inch, 2.0 * inch, 3.4 * inch, 0.8 * inch, 0.8 * inch, FW - 8.0 * inch]))
story.append(Spacer(1, 6))
leg = [[CH('Elemento'), CH('Qué es')],
       [C('Canto L1 · L2 · A1 · A2'), C('● = lleva canto en ese lado (LARGO 1, LARGO 2, ANCHO 1, ANCHO 2).')],
       [C('Cant. B / Cant. G'), C('Cantidad en el despiece y en el ensamble. Vacía = ese listado no trae la línea.')],
       [C('Cruce'), C('✔ coinciden · ≈ código distinto o medidas a revisar · Solo B / Solo G = está en un solo listado · ✖ cantidades distintas.')],
       [C('Ubicación en planos'), C('Leída automáticamente de los números [n] dibujados en las elevaciones.')]]
story.append(tbl(leg, [1.9 * inch, FW - 1.9 * inch], font=7))

def module_flow(m, a):
    flow = [Bookmark('%s · %s' % (m['no'], m['nombre'][:60]), 1)]
    hb = Table([[Paragraph('<font color="white"><b>%s</b></font>' % m['no'], st('n', fn='FB', fs=15, ld=17, tc=colors.white, alignment=1)),
                 Paragraph('<font color="white"><b>%s</b></font><br/><font color="#cfd6e2" size="7">%s · %s · Código %s · %s     Dimensiones: %s</font>' %
                           (m['nombre'], a['nombre'], a['pres'], m['cod1'], m['cod2'], m['dim']), st('hn', fn='FB', fs=10.5, ld=13, tc=colors.white))]],
               colWidths=[0.65 * inch, FW - 0.65 * inch])
    hb.setStyle(TableStyle([('BACKGROUND', (0, 0), (0, 0), colors.HexColor('#111827')), ('BACKGROUND', (1, 0), (1, 0), BAND),
                            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('TOPPADDING', (0, 0), (-1, -1), 4), ('BOTTOMPADDING', (0, 0), (-1, -1), 4), ('LEFTPADDING', (1, 0), (1, 0), 7)]))
    flow += [hb, Spacer(1, 4)]
    ma = mod_alerts.get(m['id'])
    if ma:
        rows = [[Paragraph('<font color="%s">●</font> <b>%s</b>' % (hexc(LV[lv][1]), LV[lv][0]), CELL), C(tx)] for lv, tx in ma]
        at = Table(rows, colWidths=[0.85 * inch, FW - 0.85 * inch])
        at.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), WARNBG), ('BOX', (0, 0), (-1, -1), 0.5, WARN), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                                ('TOPPADDING', (0, 0), (-1, -1), 1.5), ('BOTTOMPADDING', (0, 0), (-1, -1), 1.5)]))
        flow += [at, Spacer(1, 4)]
    g = m['g']; left_w = 2.9 * inch
    ip = 'rend/p%03d.jpg' % g['pag_g'] if g else None
    if ip and os.path.exists(ip):
        iw, ih = PI.open(ip).size; maxh = 1.35 * inch if m['cod1'] in ('SPFP', 'CV') else 1.85 * inch
        w = left_w - 8; h = w * ih / iw
        if h > maxh: h = maxh; w = h * iw / ih
        left = Image(ip, width=w, height=h)
    else:
        left = Paragraph('<font color="#6b7280">Sin dibujo en el listado de ensamble%s.</font>' % ('' if g else ' (no aparece en G)'), SM)
    info = [[CH('Dato'), CH('Valor'), CH('Fuente')],
            [C('Nombre en ensamble'), C(g['nombre'] if g and g['nombre'] else '—'), C('G')],
            [C('Colores'), C(g['color'].replace('Armazon', 'Armazón') if g and g['color'] else '—'), C('G')],
            [C('Ubicación en planos'), C(', '.join(m['ubic']) or 'Sin número en los planos'), C('Planos')],
            [C('Páginas origen'), C('Despiece pág. %s · Ensamble %s' % (', '.join(map(str, m['pag_b'])), ('pág. ' + ', '.join(map(str, [g['pag_g']] + g.get('extra_pags', [])))) if g else 'no aparece')), C('—')]]
    right = [tbl(info, [1.3 * inch, FW - left_w - 1.3 * inch - 0.55 * inch - 10, 0.55 * inch], font=7)]
    if m['frentes']:
        fr = [[CH(x) for x in ['Ref.', 'Pieza', 'Cant.', 'Largo', 'Alto', 'Panel', 'Perf. sup', 'Perf. inf', 'Perf. izq', 'Perf. der']]]
        for f in m['frentes']:
            fr.append([C(f['ref']), C(f['pieza']), CB(f['cant']), C(f['largo']), C(f['alto']), C(f['panel']), C(X(f['p_sup'])), C(X(f['p_inf'])), C(X(f['p_izq'])), C(X(f['p_der']))])
        rw = FW - left_w - 10; fixed = [0.75, 0.4, 0.45, 0.45, 0.45, 0.52, 0.52, 0.52, 0.52]
        right.append(tbl(fr, [0.75 * inch, rw - sum(fixed) * inch] + [x * inch for x in fixed[1:]], title='FRENTES'))
    top = Table([[left, right]], colWidths=[left_w, FW - left_w])
    top.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (0, 0), 10),
                             ('RIGHTPADDING', (1, 0), (1, 0), 0), ('ALIGN', (0, 0), (0, 0), 'CENTER'), ('BOX', (0, 0), (0, 0), 0.35, LINE)]))
    flow.append(top)
    if m['piezas']:
        ph = [[CH(x) for x in ['Ref.', 'Pieza', 'Cant.', 'Color', 'Med. largo', 'Med. prof.', 'Corte largo', 'Corte prof.', 'Esp.', 'Tablero', 'Canto L1', 'Canto L2', 'Canto A1', 'Canto A2']]]
        for p in m['piezas']:
            ph.append([C(p['ref']), C(p['pieza']), CB(p['cant']), C(p['color']), C(p['m_largo']), C(p['m_prof']), C(p['c_largo']), C(p['c_prof']), C(p['esp']),
                       C(p['tablero']), C(X(p['k_l1'])), C(X(p['k_l2'])), C(X(p['k_a1'])), C(X(p['k_a2']))])
        ws = [0.75, 1.9, 0.4, 1.3, 0.6, 0.6, 0.65, 0.65, 0.45, 0.95, 0.5, 0.5, 0.5, 0.5]; k = FW / inch / sum(ws)
        flow.append(tbl(ph, [x * k * inch for x in ws], title='DESPIECE · SEMIELABORADOS'))
    if m['hw']:
        hh = [[CH(x) for x in ['Categoría', 'Ref. B', 'Ref. G', 'Descripción', 'Cant. B', 'Cant. G', 'Color', 'Medida B', 'Medida G', 'Cruce']]]
        for r in m['hw']:
            lab, colr = EST[r['estado']]
            hh.append([C(r['cat']), C(r['refb'] or '—'), C(r['refg'] or '—'), C(r['desc']), CB(r['cb'] or '—'), CB(r['cg'] or '—'), C(r['color'] or '—'),
                       C(r['medb'] or '—'), C(r['medg'] or '—'),
                       Paragraph('<font color="%s"><b>%s</b></font>%s' % (hexc(colr), lab, ('<br/><font size="5.8" color="#6b7280">%s</font>' % r['nota']) if r.get('nota') else ''), CELL)])
        ws = [1.05, 1.0, 0.75, 2.8, 0.42, 0.42, 0.7, 0.8, 1.15, 0.95]; k = FW / inch / sum(ws)
        flow.append(tbl(hh, [x * k * inch for x in ws], title='HERRAJES, PERFILES Y COMPONENTES · cruce despiece (B) ↔ ensamble (G)'))
    flow += [Spacer(1, 4), Paragraph('REVISADO POR: ______________________________      FECHA: ______________', SMM)]
    return flow

for a in AREAS.values():
    ms = sorted([m for m in B if m['pres'] == a['pres']], key=lambda m: (m['cod1'].startswith('ZOC'), int(m['no'])))
    story.append(PageBreak()); story.append(Bookmark('%s · %s' % (a['pres'], a['nombre']), 0))
    band = Table([[Paragraph('%s · %s' % (a['nombre'], a['pres']), HA)]], colWidths=[FW])
    band.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), BAND), ('TOPPADDING', (0, 0), (-1, -1), 10), ('BOTTOMPADDING', (0, 0), (-1, -1), 10), ('LEFTPADDING', (0, 0), (-1, -1), 12)]))
    story += [band, Spacer(1, 6)]
    story.append(Paragraph('Módulos del área: ' + ', '.join('<b>%s</b> %s' % (m['no'], m['nombre'].lower()[:40]) for m in ms), SM)); story.append(Spacer(1, 6))
    al = [(lv, mo, tx) for lv, pres, mo, tx in alerts if pres == a['pres']]
    if al:
        rows, ex = alert_rows(al)
        story.append(tbl([[CH('Nivel'), CH('Módulos'), CH('Punto a revisar')]] + rows, [0.85 * inch, 1.6 * inch, FW - 2.45 * inch], zebra=False, extra=ex, font=7, title='PUNTOS A REVISAR · ' + a['nombre']))
    else:
        story.append(Paragraph('Sin puntos a revisar en esta área.', SMM))
    for p in a['planos']:
        story.append(PageBreak()); story.append(Bookmark('Plano · %s' % p['titulo'], 1))
        tg = [t['no'] for t in p['tags']]
        story.append(Paragraph('%s · %s <font size="8" color="#6b7280">%s</font>' % (a['nombre'], p['titulo'], ('· módulos: ' + ', '.join(dict.fromkeys(tg))) if tg else ''), H2))
        ipath = os.path.join(PLANDIR, p['file'] + '.jpg'); iw, ih = PI.open(ipath).size
        mh = doc.height - 0.45 * inch; w = FW; h = w * ih / iw
        if h > mh: h = mh; w = h * iw / ih
        story.append(Image(ipath, width=w, height=h))
    first = True
    for m in ms:
        fl = module_flow(m, a)
        big = len(m['piezas']) + len(m['hw']) > 14
        if first or big: story.append(PageBreak()); story += fl
        else: story += [CondPageBreak(0.1 * inch), KeepTogether([Spacer(1, 10)] + fl)]
        first = False

# ---------- resumen de toda la orden
story.append(PageBreak()); story.append(Bookmark('Resumen de materiales', 0))
story.append(Paragraph('Resumen consolidado de la orden %s (todas las áreas)' % OF, H2))
story.append(Paragraph('Totales sumando todas las hojas del despiece (B). Área y canto son cálculos, sin merma.', SMM))
tot = OrderedDict()
for m in B:
    for h in m['herrajes']:
        e = tot.setdefault(h['ref'] + '|' + h['largo'], {'ref': h['ref'], 'desc': h['desc'], 'color': h['color'], 'largo': h['largo'], 'cant': 0, 'mods': []})
        e['cant'] += int(h['cant']); e['mods'].append(m['id'])
rows = [[CH(x) for x in ['Categoría', 'Ref.', 'Descripción', 'Color', 'Largo', 'Cant. total', 'Áreas']]]
summ_hw = []
for e in sorted(tot.values(), key=lambda e: (e['ref'], int(e['largo'] or 0))):
    ar = list(OrderedDict.fromkeys(AREAS['20-' + i.split('-')[0]]['nombre'] for i in e['mods']))
    rows.append([C(CAT.get(e['ref'].split('/')[0], '')), C(e['ref']), C(e['desc']), C(e['color']), C(e['largo'] or '—'), CB(e['cant']), C(', '.join(ar))])
    summ_hw.append({'cat': CAT.get(e['ref'].split('/')[0], ''), 'ref': e['ref'], 'desc': e['desc'], 'color': e['color'], 'largo': e['largo'], 'cant': e['cant'], 'mods': list(OrderedDict.fromkeys(e['mods']))})
ws = [1.1, 1.15, 3.5, 0.8, 0.5, 0.65, 2.2]; k = FW / inch / sum(ws)
story.append(tbl(rows, [x * k * inch for x in ws], title='Materias primas (herrajes, perfiles y zócalos)'))
brd = OrderedDict()
for m in B:
    for p in m['piezas']:
        e = brd.setdefault((p['tablero'], p['color']), {'pzs': 0, 'm2': 0.0, 'canto': 0.0}); q = int(p['cant']); L = float(p['c_largo']); A = float(p['c_prof'])
        e['pzs'] += q; e['m2'] += q * L * A / 1e6; e['canto'] += q * ((p['k_l1'] + p['k_l2']) * L + (p['k_a1'] + p['k_a2']) * A) / 1000
rows = [[CH(x) for x in ['Tablero', 'Color', 'Piezas', 'Área de corte (m²)', 'Canto (m lineales)']]] + \
       [[C(t), C(c), CB(e['pzs']), C('%.2f' % e['m2']), C('%.2f' % e['canto'])] for (t, c), e in brd.items()]
story.append(CondPageBreak(2 * inch)); story.append(tbl(rows, [2.0 * inch, 2.4 * inch, 0.9 * inch, 1.5 * inch, 1.5 * inch], title='Tableros del despiece'))
fr = OrderedDict()
for m in B:
    for f in m['frentes']:
        e = fr.setdefault((f['ref'], f['pieza'], f['panel']), {'pzs': 0, 'm2': 0.0, 'mods': []}); q = int(f['cant'])
        e['pzs'] += q; e['m2'] += q * float(f['largo']) * float(f['alto']) / 1e6; e['mods'].append(m['id'])
rows = [[CH(x) for x in ['Ref.', 'Frente', 'Panel', 'Piezas', 'Área (m²)']]] + [[C(r), C(pz), C(pa), CB(e['pzs']), C('%.2f' % e['m2'])] for (r, pz, pa), e in fr.items()]
story.append(CondPageBreak(1.5 * inch)); story.append(tbl(rows, [1.0 * inch, 4.5 * inch, 0.8 * inch, 0.8 * inch, 1.0 * inch], title='Frentes'))
doc.build(story)
print('pdf ok', OUT, 'alertas', len(alerts))

# ---------- datos para la app
if APP:
    os.makedirs(APP + '/img', exist_ok=True)
    areas_out = []
    for a in AREAS.values():
        pls = []
        for p in a['planos']:
            dst = 'img/%s.jpg' % p['id']; shutil.copy(os.path.join(PLANDIR, p['file'] + '.jpg'), APP + '/' + dst)
            iw, ih = PI.open(os.path.join(PLANDIR, p['file'] + '.jpg')).size
            pls.append({'id': p['id'], 't': p['titulo'], 'img': dst, 'w': iw, 'h': ih,
                        'hs': [{'no': t['no'], 'ok': t['ok'], 'x': t['x'], 'y': t['y'], 'w': t['w'], 'h': t['h']} for t in p['tags']]})
        areas_out.append({'pres': a['pres'], 'nombre': a['nombre'], 'planos': pls})
    mods = []
    for m in B:
        g = m['g']; img = None
        if g and os.path.exists('rend/p%03d.jpg' % g['pag_g']):
            img = 'img/m%s.jpg' % m['id']; shutil.copy('rend/p%03d.jpg' % g['pag_g'], APP + '/' + img)
        mods.append({'id': m['id'], 'pres': m['pres'], 'no': m['no'], 'cod': m['cod1'] + ' · ' + m['cod2'], 'nombre': m['nombre'], 'dim': m['dim'],
                     'color': g['color'].replace('Armazon', 'Armazón') if g and g['color'] else '', 'pag_b': m['pag_b'], 'pag_g': g['pag_g'] if g else None,
                     'img': img, 'ubic': m['ubic'], 'frentes': m['frentes'], 'piezas': m['piezas'],
                     'hw': [{k: r.get(k, '') for k in ('cat', 'refb', 'refg', 'desc', 'cb', 'cg', 'color', 'medb', 'medg', 'estado', 'nota')} for r in m['hw']],
                     'alertas': [{'nivel': lv, 'texto': tx} for lv, tx in mod_alerts.get(m['id'], [])]})
    summ_brd = [{'tablero': t, 'color': c, 'pzs': e['pzs'], 'm2': round(e['m2'], 2), 'canto': round(e['canto'], 2)} for (t, c), e in brd.items()]
    summ_fr = [{'ref': r, 'frente': pz, 'panel': pa, 'pzs': e['pzs'], 'm2': round(e['m2'], 2), 'mods': list(OrderedDict.fromkeys(e['mods']))} for (r, pz, pa), e in fr.items()]
    json.dump({'orden': {'of': OF, 'obra': OBRA, 'fecha_listados': FECHA_L}, 'areas': areas_out, 'modulos': mods,
               'alertas': [{'nivel': a, 'pres': b, 'modulo': c, 'texto': t} for a, b, c, t in alerts],
               'resumen': {'herrajes': summ_hw, 'tableros': summ_brd, 'frentes': summ_fr}}, open(APP + '/data.json', 'w'), ensure_ascii=False)
    print('app data ok', len(mods))
