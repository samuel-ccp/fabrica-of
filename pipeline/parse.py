"""Parse the Teowin OF873 despiece (B) and ensamble (G) PDFs into JSON."""
import json, re, sys
import pdfplumber

B_PATH, G_PATH, OUT = sys.argv[1], sys.argv[2], sys.argv[3]


def lines_of(page, tol=4.5):
    ws = sorted(page.extract_words(), key=lambda w: (w['top'], w['x0']))
    lines = []
    for w in ws:
        if lines and abs(w['top'] - lines[-1]['top']) <= tol:
            lines[-1]['words'].append(w)
        else:
            lines.append({'top': w['top'], 'words': [w]})
    for l in lines:
        l['words'].sort(key=lambda w: w['x0'])
        l['text'] = ' '.join(w['text'] for w in l['words'])
    return lines


def cx(w):
    return (w['x0'] + w['x1']) / 2


def col(words, lo, hi):
    return ' '.join(w['text'] for w in words if lo <= cx(w) < hi).strip()


def flag(words, lo, hi):
    return 1 if any(lo <= cx(w) < hi and w['text'] == '1' for w in words) else 0


# ---------------- B: despiece ----------------
modules = []
cur = None
section = None
pdf = pdfplumber.open(B_PATH)
pres = None
curp = {}; secp = {}
for pno, page in enumerate(pdf.pages, start=1):
    cur = None; section = None; pres = None
    for l in lines_of(page):
        t = l['text']
        W = l['words']
        mp = re.search(r'PRESUPUESTO:\s*(\d{2}-\d{5})', t)
        if mp:
            pres = mp.group(1); cur = curp.get(pres); section = secp.get(pres)
        if t.startswith(('LISTADO DETALLADO', 'Fecha:', 'Orden de fabric', 'REVISADO POR')):
            continue
        m = re.match(r'^(\d+)\s+(\S+)\s+(\S+)\s+(.+)$', t)
        if m and W[0]['x0'] < 60 and cx(W[0]) < 60 and not W[0]['text'].startswith(('PZC', 'GC')) and W[3]['x0'] > 150:
            cur = {'pres': pres, 'no': m.group(1), 'cod1': m.group(2), 'cod2': m.group(3),
                   'nombre': m.group(4).strip(), 'dim': '', 'pag_b': [pno],
                   'frentes': [], 'piezas': [], 'herrajes': []}
            modules.append(cur)
            section = None; curp[pres] = cur; secp[pres] = None
            continue
        if cur is None:
            continue
        if pno not in cur['pag_b']:
            cur['pag_b'].append(pno)
        if t.startswith('Dimensiones'):
            cur['dim'] = t.replace('Dimensiones', '').strip()
            continue
        if t == 'FRENTES':
            section = 'F'; secp[pres] = section; continue
        if t == 'SEMIELABORADOS':
            section = 'S'; secp[pres] = section; continue
        if t.startswith('MATERIAS PRIMAS'):
            section = 'M'; secp[pres] = section; continue
        ref = W[0]['text']
        if W[0]['x0'] > 45:
            continue  # header rows
        if section == 'F' and '/' in ref:
            cur['frentes'].append({
                'ref': ref, 'pieza': col(W, 100, 470), 'cant': col(W, 470, 500),
                'largo': col(W, 500, 545), 'alto': col(W, 545, 590), 'panel': col(W, 590, 630),
                'p_sup': flag(W, 630, 669), 'p_inf': flag(W, 669, 707),
                'p_izq': flag(W, 707, 746), 'p_der': flag(W, 746, 790)})
        elif section == 'S' and '/' in ref:
            cur['piezas'].append({
                'ref': ref, 'pieza': col(W, 100, 270), 'cant': col(W, 270, 305),
                'color': col(W, 305, 400), 'm_largo': col(W, 400, 435), 'm_prof': col(W, 435, 466),
                'c_largo': col(W, 466, 500), 'c_prof': col(W, 500, 532), 'esp': col(W, 532, 565),
                'tablero': col(W, 565, 670),
                'k_l1': flag(W, 670, 710), 'k_l2': flag(W, 710, 748),
                'k_a1': flag(W, 748, 786), 'k_a2': flag(W, 786, 830)})
        elif section == 'M' and '/' in ref:
            cur['herrajes'].append({
                'ref': ref, 'desc': col(W, 100, 470), 'cant': col(W, 470, 520),
                'color': col(W, 520, 640), 'largo': col(W, 640, 700), 'prof': col(W, 700, 745),
                'alt': col(W, 745, 800)})

# ---------------- G: ensamble ----------------
gmods = []
gpdf = pdfplumber.open(G_PATH)
for pno, page in enumerate(gpdf.pages, start=1):
    txt = page.extract_text()
    L = [x.strip() for x in txt.split('\n') if x.strip()]
    g = {'pag_g': pno, 'no': None, 'nombre': '', 'dim': '', 'color': '', 'grupos': [], 'pres': None, 'ref': '', 'cliente': ''}
    ws = page.extract_words()
    for lab, key in (('Presupuesto:', 'pres'), ('Referencia:', 'ref'), ('Cliente:', 'cliente')):
        lw = [w for w in ws if w['text'] == lab]
        if lw:
            a = lw[0]
            g[key] = ' '.join(w['text'] for w in sorted(ws, key=lambda w: w['x0']) if abs(w['top'] - a['top']) < 6 and w['x0'] > a['x1'] and w['x0'] < a['x1'] + 260).strip()
    mpz = re.search(r'\b(\d{2}-\d{5})\b', txt)
    if not g['pres'] and mpz: g['pres'] = mpz.group(1)
    if g['pres']:
        mm = re.match(r'(\d{2}-\d{5})', g['pres']); g['pres'] = mm.group(1) if mm else g['pres']
    grp = None
    for x in L:
        if x.startswith('Dimensiones'):
            g['dim'] = x.replace('Dimensiones', '').strip(); continue
        mc = re.search(r'(Armazon Color.*)$', x)
        if mc:
            g['color'] = mc.group(1).strip(); continue
        mn = re.match(r'^(\d{1,4}) ([A-ZÁÉÍÓÚÑ]{3,}.*)$', x)
        if mn and g['no'] is None and not re.search(r'\d+,\dud\.', x) and 'Cantidad' not in x:
            g['no'] = mn.group(1); continue
        mh = re.match(r'^(.*?)\s+Cantidad Dimensiones$', x)
        if mh:
            grp = {'grupo': mh.group(1), 'items': []}
            g['grupos'].append(grp); continue
        if grp is not None:
            mi = re.match(r'^(\S+)\s+(.*?)\s+(\d+,\d)ud\.(?:\s+de\s+(.*))?$', x)
            if mi:
                grp['items'].append({'ref': mi.group(1), 'desc': mi.group(2), 'cant': mi.group(3),
                                     'medida': (mi.group(4) or '').strip()})
                continue
    # name = line after "Presupuesto" until "Dimensiones" (longest duplicated text)
    for x in L:
        if x.startswith(('MUEBLE', 'PANEL')) and 'Cantidad' not in x and len(x) > len(g['nombre']):
            g['nombre'] = x
    gmods.append(g)

json.dump({'b': modules, 'g': gmods}, open(OUT, 'w'), ensure_ascii=False, indent=1)
print(len(modules), 'modulos B;', len(gmods), 'paginas G')
for m in modules:
    print(m['pres'], m['no'], m['cod1'], m['cod2'], m['nombre'][:45], m['dim'], m['pag_b'],
          len(m['frentes']), len(m['piezas']), len(m['herrajes']))
for g in gmods:
    print('G', g['pag_g'], g['pres'], repr(g['ref']), g['no'], g['nombre'][:50], g['dim'], [(x['grupo'], len(x['items'])) for x in g['grupos']])
