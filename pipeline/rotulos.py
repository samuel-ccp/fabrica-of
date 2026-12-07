import cv2,numpy as np,subprocess,re,sys,os,json
import tempfile,os as _os
TMP=_os.path.join(tempfile.gettempdir(),'rotulo_c.png')
def ocr(img):
    cv2.imwrite(TMP,img)
    t=subprocess.run(['tesseract',TMP,'-','--psm','7','-c','tessedit_char_whitelist=[]0123456789'],capture_output=True,text=True).stdout.strip()
    return t
def find(f,nums=None):
    g=cv2.imread('planos/'+f,0)
    H,W=g.shape
    g=g[:int(H*0.9)]  # sin cajetín
    bw=(g<200).astype(np.uint8)*255
    res=[]
    # buscar corchetes: componentes altos y delgados
    n,lab,st,cen=cv2.connectedComponentsWithStats(bw,8)
    br=[i for i in range(1,n) if 14<=st[i,3]<=34 and 2<=st[i,2]<=9 and st[i,4]<st[i,2]*st[i,3]*0.8]
    pts=[(st[i,0],st[i,1],st[i,2],st[i,3]) for i in br]
    used=set()
    for a in range(len(pts)):
        xa,ya,wa,ha=pts[a]
        for b in sorted(range(len(pts)),key=lambda j:pts[j][0]):
            if a==b:continue
            xb,yb,wb,hb=pts[b]
            if abs(ya-yb)<=3 and abs(ha-hb)<=3 and 12<xb-xa<75:
                x0,x1=xa,xb+wb;y0,y1=min(ya,yb),max(ya+ha,yb+hb)
                crop=g[y0-1:y1+1,x0-1:x1+1]
                if crop.size==0:continue
                inner=g[y0:y1,x0+wa+1:xb-1]
                if (inner<200).sum()<=10: break
                votes={}
                for fx in (3,4,5):
                    for th in (150,170,200):
                        big=cv2.resize(crop,None,fx=fx,fy=fx,interpolation=cv2.INTER_CUBIC)
                        big=cv2.threshold(big,th,255,cv2.THRESH_BINARY)[1]
                        big=cv2.copyMakeBorder(big,20,20,20,20,cv2.BORDER_CONSTANT,value=255)
                        t=ocr(big)
                        m=re.fullmatch(r'\[(\d{1,3})\]?|\[?(\d{1,3})\]',t)
                        if m:
                            v=str(int(m.group(1) or m.group(2)));votes[v]=votes.get(v,0)+1
                        if fx==4 and th==170 and m and (nums is None or v in nums) and votes.get(v)==1 and len(votes)==1:
                            pass
                if votes:
                    # se prefiere la lectura que existe en los listados del área; si no, la más votada
                    cand=sorted(votes.items(),key=lambda kv:(-(nums is not None and kv[0] in nums),-kv[1]))
                    v,cnt=cand[0]
                    res.append({'no':v,'x':int(x0),'y':int(y0),'w':int(x1-x0),'h':int(y1-y0),'votes':votes})
                break
    # quitar duplicados
    out=[]
    for r in res:
        if not any(abs(r['x']-o['x'])<10 and abs(r['y']-o['y'])<10 for o in out): out.append(r)
    return out
if __name__=='__main__':
    for f in sys.argv[1:]:
        r=find(f);print(f,sorted([(x['no'],x['raw']) for x in r],key=lambda v:int(v[0])))
