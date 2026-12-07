"""Paso 1 — Preparar imágenes de una OF.
Uso: python3 preparar.py <carpeta_OF>
  <carpeta_OF> contiene los PDF de planos (PLANTA, ELEVACIONn / ALZADOn) y LISTADOS/ con el despiece (B) y el ensamble (G).
Genera: planos/<nombre>.jpg (200 ppp) y rend/pNNN.jpg (render 3D de cada página del ensamble, recortado)."""
import os,sys,glob,subprocess,shutil
from PIL import Image,ImageChops
OF=sys.argv[1]
os.makedirs('planos',exist_ok=True);os.makedirs('rend',exist_ok=True);os.makedirs('src',exist_ok=True)
for pdf in sorted(glob.glob(os.path.join(OF,'*.pdf'))):
    base=os.path.splitext(os.path.basename(pdf))[0]
    subprocess.run(['pdftoppm','-r','200','-jpeg','-singlefile',pdf,'planos/'+base],check=True)
lst=glob.glob(os.path.join(OF,'LISTADOS','*.pdf'))
B=[p for p in lst if 'DESPIECE' in p.upper() or ' B ' in p.upper()]
G=[p for p in lst if 'ENSAMBLE' in p.upper() or ' G ' in p.upper()]
if not B or not G: sys.exit('No encontré los listados B (despiece) y G (ensamble) en LISTADOS/: '+str(lst))
shutil.copy(B[0],'src/B.pdf');shutil.copy(G[0],'src/G.pdf')
tmp='rend/_x';os.makedirs(tmp,exist_ok=True)
subprocess.run(['pdfimages','-j','-p','src/G.pdf',tmp+'/i'],check=True)
pages={}
for f in os.listdir(tmp):
    pg=int(f.split('-')[1]);sz=os.path.getsize(os.path.join(tmp,f))
    if sz>pages.get(pg,(0,''))[0]: pages[pg]=(sz,f)
for pg,(_,f) in sorted(pages.items()):
    im=Image.open(os.path.join(tmp,f)).convert('RGB')
    bb=ImageChops.difference(im,Image.new('RGB',im.size,(255,255,255))).getbbox()
    if bb: im=im.crop(bb)
    im.thumbnail((900,900));im.save('rend/p%03d.jpg'%pg,quality=85)
shutil.rmtree(tmp)
print('planos:',len(os.listdir('planos')),'renders:',len(pages))
