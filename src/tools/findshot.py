"""화면 캡처 조각이 어느 그림에서 왔는지: findshot.py 캡처.png x0,y0,x1,y1 [경로정규식] (화면 가로 778 -> 그림 640 비율 자동 보정, 배경색=조각 모서리)"""
import sys,cv2,numpy as np; sys.path.insert(0,'tools/py'); import txd,findimg
from PIL import Image
im=Image.open(sys.argv[1]).convert('RGB'); x0,y0,x1,y1=map(int,sys.argv[2].split(',')); c=im.crop((x0,y0,x1,y1)); bg=np.array(c.getpixel((c.width-1,0)),float); R=[]
Ts=[np.array(c.resize((max(4,round(c.width*k/1.2157)),max(4,round(c.height*v))),Image.BOX)).astype(np.float32) for k,v in((1,1),(1.216,1),(1/.9,1/.9),(1/.8,1/.8),(1/.7,1/.7),(1/1.2,1/1.2))]
for q,b in findimg.items(sys.argv[3] if len(sys.argv)>3 else r'^(layout|images/(etc|eg|operoom|gallery)|battle/(misc|scene/system)|ssas|stageselect|foundation|wii)'):
    try: E=txd.ents(b)
    except Exception: continue
    for t in E:
        try: a=txd.decode(b,t).astype(float)
        except Exception: continue
        A=a[...,3:]/255; I=(a[...,:3]*A+bg*(1-A)).astype(np.float32)
        for j,T in enumerate(Ts):
            if I.shape[0]<T.shape[0] or I.shape[1]<T.shape[1]: continue
            r=cv2.matchTemplate(I,T,cv2.TM_SQDIFF_NORMED); m,_,at,_=cv2.minMaxLoc(r); R.append((m,q,t[0],t[1],t[2:4],j,at))
for r in sorted(R)[:12]: print(round(r[0],4),*r[1:])
