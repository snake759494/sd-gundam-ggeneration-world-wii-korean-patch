"""원본 그림 안에서 특정 조각 찾기: findimg.py 경로#번호 x0,y0,x1,y1 [경로정규식]  (작업폴더에서 실행)"""
import sys,re,glob,cv2,numpy as np; sys.path.insert(0,'tools/py'); import txd,zko
from concurrent.futures import ThreadPoolExecutor
def L(a): a=a.astype(np.float32); return ((a[...,:3].max(2))*a[...,3]/255).astype(np.float32)
def items(rx):
    for p in glob.glob('work/x/data/**/*',recursive=True):
        q=p.replace('\\','/')[12:]
        if not re.search(rx,q) or not q.endswith(('.txd','.zip')): continue
        b=open(p,'rb').read()
        if q.endswith('.txd'): yield q,b
        else:
            for e in zko.read(b)[0]:
                d=zko.get(e)
                if d[12:16]==b'\0TXD': yield q+':'+e[1].decode('cp932'),d
if __name__=='__main__':
    n,i=sys.argv[1].split('#'); b=open('work/x/data/'+n+'.txd','rb').read(); x0,y0,x1,y1=map(int,sys.argv[2].split(',')); T=L(txd.decode(b,txd.ents(b)[int(i)]))[y0:y1,x0:x1]
    for q,b in items(sys.argv[3] if len(sys.argv)>3 else r'^(layout|images/etc|battle)/'):
        for t in txd.ents(b):
            try: a=L(txd.decode(b,t))
            except Exception: continue
            if a.shape[0]<T.shape[0] or a.shape[1]<T.shape[1]: continue
            r=((a.shape[0]-T.shape[0]+1),0) and cv2.matchTemplate(a,T,cv2.TM_SQDIFF)/(T**2).sum(); m,_,at,_=cv2.minMaxLoc(r); m=1-m
            if m>.6: print(q,t[0],t[1],t[2:4],round(m,2),at)
