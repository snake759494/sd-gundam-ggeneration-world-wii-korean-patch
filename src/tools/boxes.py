"""한글화 대상 그림에서 글자 덩어리 상자를 찾아 번호를 매긴 확대도(work/im/*.png)와 work/im/boxes.json 을 만든다"""
import sys,glob,json,os,hashlib,numpy as np,cv2; sys.path.insert(0,'tools/py'); import txd,sheet
from PIL import Image,ImageDraw,ImageFont
F=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',13); L='''layout/adhoclay 1 3 5 6
layout/cllgetchara 0 2
layout/cllhint 0 2
layout/clltop 0 1
layout/cllunitselect 1 2
layout/devplan 0 1
layout/exopen 0
layout/gallery 4 5 6 8 10 11
layout/gameover 0
layout/mapcapturelist 1
layout/opegallery 1 4 5 6
layout/operoom1 18 19
layout/operoom2 1 5 6 8 9
layout/operoom3 3 4 6 8 18
layout/remotectrl 4 5 6 11 14 15 17 18 20 21 26
layout/saveload 0 1 2 3 4 5 10 11 12
layout/sscapital 1 2
layout/ssmasterselect 116 118 #
layout/ssworldtour 8 10
layout/sstopmenu 0 1 2 4 5 6 7
layout/stageclear 1 2
layout/system 1 4 6
layout/title 10 13
layout/tmap 0 3 5 6 7 8 9 11 12 15 26
layout/tmapps 3
battle/misc/parts 0
images/etc/tmapcommon 6 12'''
_Z={}
def load(rel):
    if ':' in rel:
        if not _Z: import pickle; _Z.update({k[5:] if k.startswith('data/') else k:v for k,v in pickle.load(open('work/zt.pkl','rb')).items()})
        return rel,_Z[rel]
    p=glob.glob(f'work/x/data/{rel}.txd') or glob.glob(f'work/x/data/**/{rel.split("/")[-1]}.txd',recursive=True); return p[0].replace('\\','/'),open(p[0],'rb').read()
def find(a,gx=7,gy=1,th=40):
    m=(a[...,3]>th).astype(np.uint8); m=cv2.dilate(m,np.ones((2*gy-1 or 1,2*gx+1),np.uint8)); n,_,s,_=cv2.connectedComponentsWithStats(m,connectivity=4); r=[]
    for x,y,w,h,ar in s[1:]:
        q=a[y:y+h,x:x+w,3]>th; ys=np.where(q.any(1))[0]; xs=np.where(q.any(0))[0]
        if len(ys): r.append((int(x+xs[0]),int(y+ys[0]),int(x+xs[-1]+1),int(y+ys[-1]+1)))
    return sorted([b for b in r if b[2]-b[0]>5 and b[3]-b[1]>5],key=lambda b:(b[1]//10,b[0]))
if __name__=='__main__':
    seen={}; B={}
    for l in L.split('\n'):
        rel,*k=l.split(); p,b=load(rel); E=txd.ents(b)
        for t in E:
            if str(t[0]) not in k: continue
            a=txd.decode(b,t); h=hashlib.md5(a.tobytes()).hexdigest(); n=f'{rel}#{t[0]}'
            if h in seen: seen[h].append(n); continue
            seen[h]=[n]; B[n]=[find(a),t[2],t[3]]; i=sheet.comp(a).resize((t[2]*3,t[3]*3),Image.LANCZOS); d=ImageDraw.Draw(i)
            for j,(x0,y0,x1,y1) in enumerate(B[n][0]): d.rectangle((x0*3-1,y0*3-1,x1*3,y1*3),outline=(255,0,255)); d.text((x0*3+1,y0*3-2),str(j),font=F,fill=(255,255,0),stroke_width=2,stroke_fill=(0,0,0))
            i.save('work/im/'+n.split('/')[-1].replace('#','_')+'.png'); print(n,t[2],t[3],len(B[n][0]))
    json.dump({'B':B,'same':{v[0]:v for v in seen.values()}},open('work/im/boxes.json','w')); print({v[0]:v[1:] for v in seen.values() if len(v)>1})
