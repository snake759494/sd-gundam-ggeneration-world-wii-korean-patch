"""그림 모아보기: sheet.py 결과접두 폭 높이 파일정규식 [번호…]  -> 결과접두_0.png …  (txd 번호·이름 표시)"""
import sys,re,glob,numpy as np; sys.path.insert(0,'tools/py'); import txd
from PIL import Image,ImageDraw,ImageFont
F=ImageFont.truetype('C:/Windows/Fonts/malgun.ttf',11)
def comp(x,bg=(70,70,80)):
    x=x.astype(float); a=x[...,3:]/255; return Image.fromarray((x[...,:3]*a+np.array(bg)*(1-a)).astype(np.uint8))
def sheets(items,out,W=1500,H=1400,maxw=760):
    """items: [(표시,PIL)]"""
    c=Image.new('RGB',(W,H),(60,0,60)); d=ImageDraw.Draw(c); x=y=m=n=0; r=[]
    def flush():
        nonlocal c,d,n
        q=f'{out}_{n}.png'; c.crop((0,0,W,y+m+2)).save(q); r.append(q); n+=1; c=Image.new('RGB',(W,H),(60,0,60)); d=ImageDraw.Draw(c)
    for t,i in items:
        if i.width>maxw: i=i.resize((maxw,i.height*maxw//i.width))
        w=max(i.width,len(t)*7)
        if x+w>W: x=0; y+=m+3; m=0
        if y+i.height+14>H: flush(); x=y=m=0
        d.text((x,y),t,font=F,fill=(255,255,0)); c.paste(i,(x,y+14)); x+=w+4; m=max(m,i.height+14)
    flush(); return r
if __name__=='__main__':
    it=[]; ks=set(map(int,sys.argv[5:]))
    for p in sorted(glob.glob('work/x/data/**/*.txd',recursive=True)):
        q=p.replace('\\','/')[12:]
        if not re.search(sys.argv[4],q): continue
        b=open(p,'rb').read(); s=q.split('/')[-1][:-4]
        for t in txd.ents(b):
            if ks and t[0] not in ks: continue
            it.append((f'{s}#{t[0]} {t[2]}x{t[3]}',comp(txd.decode(b,t))))
    print(len(it),sheets(it,sys.argv[1],int(sys.argv[2]),int(sys.argv[3])))
