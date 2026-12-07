"""Lee la escala (1:20, 1:25…) del cajetín de cada plano. Genera scales.json. Si un plano sale None, escribirla a mano."""
import json,os,re,pytesseract
from PIL import Image
sc={}
for f in sorted(os.listdir('planos')):
    im=Image.open('planos/'+f);W,H=im.size
    t=pytesseract.image_to_string(im.crop((int(W*.778),int(H*.925),W,H)))
    m=re.search(r'1\s*[:;]\s*(\d+)',t);sc[f]=int(m.group(1)) if m else None
    print(f,sc[f])
json.dump(sc,open('scales.json','w'),indent=1)
