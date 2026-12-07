import subprocess,os,re,json,csv,io
from PIL import Image, ImageOps
def run(path,psm,wl=True):
    cmd=['tesseract',path,'-','--psm',str(psm)]+(['-c','tessedit_char_whitelist=[]0123456789'] if wl else [])+['tsv']
    tsv=subprocess.run(cmd,capture_output=True,text=True).stdout
    res=[]
    for row in csv.reader(io.StringIO(tsv),delimiter='\t'):
        if len(row)<12 or row[0]=='level': continue
        t=row[11].strip()
        m=re.fullmatch(r'\[(\d{1,3})\]?',t) or re.fullmatch(r'\[?(\d{1,3})\]',t)
        if m: res.append((m.group(1),*map(int,row[6:10]),float(row[10])+(15 if t.startswith('[') and t.endswith(']') else 0)))
    return res
out={}
files=[f for f in sorted(os.listdir('planos')) if f.endswith('.jpg')]
import sys
if len(sys.argv)>1: files=[f for f in files if sys.argv[1] in f]
for f in files:
    im=Image.open('planos/'+f).convert('L')
    S=2; big=im.resize((im.width*S,im.height*S),Image.LANCZOS)
    big=big.point(lambda v:255 if v>170 else 0)
    big.save('/tmp/ocr_big.png')
    found={}
    runs=[(run('/tmp/ocr_big.png',p),S) for p in (11,12)]+[(run('planos/'+f,11,False),1),(run('planos/'+f,11),1)]
    for res,sc in runs:
        for no,x,y,w,h,c in res:
            x,y,w,h=x//sc,y//sc,w//sc,h//sc
            key=(round(x/25),round(y/25))
            if key not in found or c>found[key][5]: found[key]=(no,x,y,w,h,c)
    tags=[{'no':v[0],'x':v[1],'y':v[2],'w':v[3],'h':v[4],'conf':v[5]} for v in found.values()]
    # drop duplicates overlapping
    out[f[:-4]]=tags
    print(f, sorted([t['no'] for t in tags],key=int))
if len(sys.argv)==1: json.dump(out,open('tags_pagina.json','w'))
