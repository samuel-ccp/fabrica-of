# Estándar de lectura de rótulos: método A (OCR de la página completa) + método B (pares de corchetes leídos uno a uno,
# 9 lecturas por rótulo y preferencia por números que existen en los listados del área). B manda cuando coinciden.
import json,os,re
from rotulos import find
A=json.load(open('tags_pagina.json'));d=json.load(open('data.json'))
nums={}
for m in d['b']: nums.setdefault(m['pres'],set()).add(m['no'])
out={}
for f in sorted(os.listdir('planos')):
    k=f[:-4];pres=k[:8]
    b=find(f,nums.get(pres,set()))
    out[k]=[dict(t) for t in A.get(k,[])]+[{'no':t['no'],'x':t['x'],'y':t['y'],'w':t['w'],'h':t['h'],'conf':200} for t in b]
json.dump(out,open('tags.json','w'))
print('ok',sum(len(v) for v in out.values()))

# Paso C — búsqueda dirigida: los números del listado que no salieron en ningún plano del área se buscan
# alrededor de los rótulos ya leídos (rótulos pegados o encimados, como "[18][14]").
import cv2,subprocess
def ocr_txt(img):
    cv2.imwrite('/tmp/c_c.png',img)
    return subprocess.run(['tesseract','/tmp/c_c.png','-','--psm','7','-c','tessedit_char_whitelist=[]0123456789'],capture_output=True,text=True).stdout.strip()
for pres in sorted(nums):
    keys=[k for k in out if k.startswith(pres) and 'PLANTA' not in k]
    found={t['no'] for k in keys for t in out[k]}
    falt={m['no'] for m in d['b'] if m['pres']==pres and not m['cod1'].startswith('ZOC')}-found
    if not falt: continue
    for k in keys:
        g=cv2.imread('planos/'+k+'.jpg',0)
        for t in list(out[k]):
            x0,x1=max(0,t['x']-45),t['x']+t['w']+45;y0,y1=max(0,t['y']-4),t['y']+t['h']+4
            crop=g[y0:y1,x0:x1]
            for fx,th in ((4,170),(3,150),(5,200)):
                big=cv2.threshold(cv2.resize(crop,None,fx=fx,fy=fx,interpolation=cv2.INTER_CUBIC),th,255,cv2.THRESH_BINARY)[1]
                txt=ocr_txt(cv2.copyMakeBorder(big,20,20,20,20,cv2.BORDER_CONSTANT,value=255))
                for mm in re.finditer(r'\d{1,3}',txt):
                    v=str(int(mm.group()))
                    if v in falt:
                        pos=mm.start()/max(1,len(txt))
                        nx=int(x0+pos*(x1-x0))
                        out[k].append({'no':v,'x':nx,'y':t['y'],'w':t['w'],'h':t['h'],'conf':150})
                        falt.discard(v);print('dirigida',k,v,txt)
                if not falt: break
            if not falt: break
        if not falt: break
json.dump(out,open('tags.json','w'))

# Paso C2 — rótulos pegados leídos como uno solo (CCP, dic-2026). Caso real OF869 Armario Zapatero:
# "[18][14]" se leyó como "194". Si un rótulo que NO está en el listado mide como dos rótulos, se parte
# en dos mitades y cada mitad se lee por separado; lo que coincida con números que faltan se agrega.
for pres in sorted(nums):
    keys=[k for k in out if k.startswith(pres) and 'PLANTA' not in k]
    found={t['no'] for k in keys for t in out[k]}
    falt={m['no'] for m in d['b'] if m['pres']==pres and not m['cod1'].startswith('ZOC')}-found
    if not falt: continue
    for k in keys:
        g=cv2.imread('planos/'+k+'.jpg',0)
        for t in list(out[k]):
            if t['no'] in nums[pres] or t['w']<60: continue
            # Los corchetes de los dos rótulos se montan y forman un "▯" en el medio: se prueba cortar en varios
            # puntos y leer solo dígitos a cada lado; se acepta lo que sea un número del listado que falta.
            for cut in range(t['x']+16,t['x']+t['w']-12,2):
                for x0,x1 in ((t['x']-4,cut),(cut,t['x']+t['w']+4)):
                    crop=g[max(0,t['y']-4):t['y']+t['h']+4,max(0,x0):x1]
                    big=cv2.threshold(cv2.resize(crop,None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC),170,255,cv2.THRESH_BINARY)[1]
                    cv2.imwrite('/tmp/c_c.png',cv2.copyMakeBorder(big,20,20,20,20,cv2.BORDER_CONSTANT,value=255))
                    txt=subprocess.run(['tesseract','/tmp/c_c.png','-','--psm','7','-c','tessedit_char_whitelist=0123456789'],capture_output=True,text=True).stdout.strip()
                    if txt.isdigit() and str(int(txt)) in falt:
                        hit=str(int(txt))
                        out[k].append({'no':hit,'x':max(0,x0),'y':t['y'],'w':x1-x0,'h':t['h'],'conf':150})
                        falt.discard(hit);print('partido',k,t['no'],'->',hit)
json.dump(out,open('tags.json','w'))

# Paso D — correcciones revisadas a mano (se guardan por plano y se aplican en cada reconstrucción)
if os.path.exists('correcciones.json'):
    for k,lst in json.load(open('correcciones.json')).items():
        for t in lst: out.setdefault(k,[]).append({'no':t['no'],'x':t['x'],'y':t['y'],'w':t['w'],'h':t['h'],'conf':300})

# Paso E — descartar rótulos falsos (CCP, dic-2026). Caso real OF873: entre dos rótulos pegados, p. ej. "[119] ▮ [125]",
# el método B tomó el "]" de uno y el "[" del otro como un par y leyó el trazo negro del medio como "1".
# Regla: un rótulo que NO existe en el listado y que se monta sobre otro rótulo que SÍ existe, en la misma línea,
# es una lectura falsa. Los rótulos reales de Teowin nunca se montan uno sobre otro. Las correcciones a mano (conf 300) no se tocan.
def _monta(a,b):
    sx=min(a['x']+a['w'],b['x']+b['w'])-max(a['x'],b['x'])
    sy=min(a['y']+a['h'],b['y']+b['h'])-max(a['y'],b['y'])
    return sx>4 and sy>a['h']*0.5
descartados=[]
for k,lst in out.items():
    validos=nums.get(k[:8],set())
    buenos=[t for t in lst if t['no'] in validos]
    nuevo=[]
    for t in lst:
        if t['no'] not in validos and t.get('conf',0)<300 and any(_monta(t,b) for b in buenos):
            descartados.append((k,t['no'],t['x'],t['y']));continue
        nuevo.append(t)
    out[k]=nuevo
for x in descartados: print('descartado (lectura falsa encimada):',*x)
json.dump(out,open('tags.json','w'))
