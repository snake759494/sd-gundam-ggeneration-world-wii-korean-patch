"""그림 글자 한글화. work/tr/img/*.txt 줄: 경로#번호<탭>x0,y0,x1,y1<탭>글<탭>옵션
옵션(공백으로 나눔): D=어두운 글자(밝은 광채) B=불투명 바탕 i=기울임 l/r=왼쪽/오른쪽 맞춤 w0~w4=굵기 지정 h숫자=글자 높이 t숫자=밝기 기준 n=글 없이 지우기만 k숫자=가로 최소 비율%
원본 상자 안에서 글자 색(줄별 그라데이션)과 바깥 테두리·광채(거리별 평균)를 배워 그 자리에 한글을 다시 그리고, 원래 팔레트의 가장 가까운 색으로 되돌린다."""
import sys,glob,os,re,struct,json,numpy as np,cv2; sys.path.insert(0,'tools/py'); import txd
from PIL import Image,ImageDraw,ImageFont
FT=[f'NanumSquareNeo-{x}.ttf' for x in('aLt','bRg','cBd','dEb','eHv')]; S=4; _f={}
def font(w,s):
    if (w,s) not in _f: _f[w,s]=ImageFont.truetype(FT[w],s)
    return _f[w,s]
def glyphs(t,w,px,shear=0,sx=1.):
    """높이 px(한글 잉크 기준)에 맞춘 S배 확대 마스크(잉크만 잘라냄)"""
    f0=font(w,200); b=f0.getbbox('한글가'); s=max(4,round(200*px*S/(b[3]-b[1]))); f=font(w,s); L=t.split('\\n'); W=int(max(f.getlength(l) for l in L))+40; lh=round(px*S*1.25)
    im=Image.new('L',(W,lh*len(L)+s),0); d=ImageDraw.Draw(im)
    for i,l in enumerate(L):
        if 'ν' not in l: d.text(((W-f.getlength(l))/2,i*lh),l,font=f,fill=255); continue
        g=ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf',int(s*1.05)); x=10
        for c in l: k=g if c=='ν' else f; d.text((x,i*lh+f.getmetrics()[0]),c,font=k,fill=255,anchor='ls',stroke_width=s//40 if c=='ν' else 0); x+=k.getlength(c)
    if shear: im=im.transform((im.width+int(im.height*shear),im.height),Image.AFFINE,(1,shear,-im.height*shear,0,1,0),Image.BICUBIC)
    a=np.array(im); ys=np.where(a.max(1)>60)[0]; xs=np.where(a.max(0)>60)[0]; a=a[ys[0]:ys[-1]+1,xs[0]:xs[-1]+1]
    if sx<1: a=cv2.resize(a,(max(1,round(a.shape[1]*sx)),a.shape[0]),interpolation=cv2.INTER_AREA)
    return a
def stroke(m):
    d=cv2.distanceTransform(m.astype(np.uint8),cv2.DIST_L2,5); k=(d>=cv2.dilate(d,np.ones((3,3),np.uint8))-1e-3)&(d>0); return float(np.mean(d[k]))*2 if k.any() else 1
LU=np.array([.3,.5,.2])
def clean(a,box,m=4):
    """상자 밖으로 조금 새어 나간 광채를 지움(대부분이 상자 안에 있는 덩어리만)"""
    x0,y0,x1,y1=box; X0,Y0,X1,Y1=max(0,x0-m),max(0,y0-m),min(a.shape[1],x1+m),min(a.shape[0],y1+m); Q=a[Y0:Y1,X0:X1]; inside=np.zeros(Q.shape[:2],bool); inside[y0-Y0:y1-Y0,x0-X0:x1-X0]=1
    n,L=cv2.connectedComponents((Q[...,3]>0).astype(np.uint8),connectivity=4)
    for k in range(1,n):
        c=L==k; i=(c&inside).sum(); o=c&~inside
        if i and o.sum()<i*.25: Q[o]=0
def label(a,box,t,O):
    """지우지 않고 작은 글자를 덧붙임: A c색 o외곽색"""
    g=lambda k,d:next((tuple(int(q[1:][i:i+2],16) for i in(0,2,4)) for q in O if q[0]==k and len(q)==7),d)
    fc,oc=np.array(g('c',(255,240,60)),float),np.array(g('o',(0,0,0)),float); x0,y0,x1,y1=box; w,h=x1-x0,y1-y0; ww=next((int(q[1]) for q in O if re.fullmatch(r'w\d',q)),2)
    m=glyphs(t,ww,h-3,.15 if 'i' in O else 0); sc=min(1,(w-3)*S/m.shape[1]); m=cv2.resize(m,(int(m.shape[1]*sc),m.shape[0]),interpolation=cv2.INTER_AREA)
    M=np.zeros((h*S,w*S),np.uint8); X=0 if 'l' in O else w*S-m.shape[1] if 'r' in O else (w*S-m.shape[1])//2; X=min(max(X,S),w*S-m.shape[1]); Y=(h*S-m.shape[0])//2; M[Y:Y+m.shape[0],X:X+m.shape[1]]=m
    d=cv2.distanceTransform((M<128).astype(np.uint8),cv2.DIST_L2,5)/S; z=lambda q:cv2.resize(q.astype(np.float32),(w,h),interpolation=cv2.INTER_AREA)[...,None]
    f=z(M/255.); e=np.maximum(z(np.clip(1.9-d,0,1)),f) if g('o',None) or 'A' in O else f; R=a[y0:y1,x0:x1].astype(float); al=R[...,3:]/255; P=R[...,:3]*al; P=P*(1-e)+(fc*f+oc*(e-f)); al=al*(1-e)+e; a[y0:y1,x0:x1]=np.clip(np.rint(np.concatenate([P/np.maximum(al,1e-3),al*255],2)),0,255).astype(np.uint8)
def logo(a,t,O):
    """로고 그림의 빈 자리(아래쪽 우선)에 작은 한글 제목을 자막처럼 넣음"""
    up=next((int(q[1:]) for q in O if re.fullmatch(r'u\d+',q)),0)   # u: 그림 전체를 위로
    sh=next((int(q[1:]) for q in O if re.fullmatch(r'x\d+',q)),0)   # x: 로고를 x% 로 줄여 위쪽 가운데로(아래에 자막 자리)
    if sh:
        h0,w0=a.shape[:2]; q=a.astype(np.float32); q[...,:3]*=q[...,3:]/255; k=cv2.resize(q,(round(w0*sh/100),round(h0*sh/100)),interpolation=cv2.INTER_AREA); al=np.maximum(k[...,3:],1e-3); k=np.concatenate([k[...,:3]*255/al,k[...,3:]],2); a[:]=0; x0=(w0-k.shape[1])//2; a[:k.shape[0],x0:x0+k.shape[1]]=np.clip(np.rint(k),0,255).astype(np.uint8)
    if up: a[:-up]=a[up:].copy(); a[-up:]=0
    H,W=a.shape[:2]; px=next((int(q[1:]) for q in O if re.fullmatch(r'h\d+',q)),12)
    n=t.count('\\n')+1; g=glyphs(t,3,px,0); tw=g.shape[1]//S+6; th=g.shape[0]//S+4
    z=next((int(q[1:]) for q in O if re.fullmatch(r'z\d+',q)),0); W=z or W; cw=.5 if z else .10   # z: 화면에 보이는 오른쪽 끝(가운데를 더 좋아함)
    if tw>W-2: tw=W-2
    I=cv2.integral((a[...,3].astype(np.float32)/255)); best=None; H=next((int(q[1:]) for q in O if re.fullmatch(r'b\d+',q)),H)   # b: 화면에 보이는 아래 끝
    for y in range(0,H-th+1):
        x=np.arange(0,W-tw+1); c=(I[y+th,x+tw]-I[y,x+tw]-I[y+th,x]+I[y,x])/(tw*th)+np.abs(x+tw/2-W/2)/W*cw+(H-th-y)/H*.35; k=int(c.argmin())
        if best is None or c[k]<best[0]: best=(c[k],k,y)
    c,x,y=best
    if 'f' not in O and (a[y:y+th,x:x+tw,3]>150).mean()>.22: return -1
    label(a,(x,y,x+tw,y+th),t,['A','w3','cffffff','o000000']); return c
def brush(a,box,t,O):
    """붓글씨 연출(G): 원래 글자 획의 결·불꽃 색을 그대로 옮겨 궁서체 한 글자로 바꿈"""
    x0,y0,x1,y1=box; R=a[y0:y1,x0:x1].astype(np.float32); h,w=R.shape[:2]; A=R[...,3]; mx=np.percentile(A[A>8],90); C=A>mx*.5
    n,lb,st,_=cv2.connectedComponentsWithStats(C.astype(np.uint8),connectivity=8)
    for k in range(1,n):
        if st[k][4]<12 or (st[k][4]<C.sum()*.08 and (st[k][1]==0 or st[k][0]==0 or st[k][1]+st[k][3]==h or st[k][0]+st[k][2]==w)): C[lb==k]=0; R[lb==k]=0; A[lb==k]=0
    ys=np.where(C.any(1))[0]; xs=np.where(C.any(0))[0]; X0,X1,Y0,Y1=xs[0],xs[-1]+1,ys[0],ys[-1]+1; W,H=X1-X0,Y1-Y0
    DT=lambda m:cv2.distanceTransform(m.astype(np.uint8),cv2.DIST_L2,5); sd=DT(C)-DT(~C); f=ImageFont.truetype('C:/Windows/Fonts/batang.ttc',400,index=2); best=None
    for sw in range(0,34,3):
        im=Image.new('L',(700,700),0); ImageDraw.Draw(im).text((350,350),t,font=f,fill=255,anchor='mm'); g=np.array(im); g=cv2.dilate(g,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*sw+1,2*sw+1))) if sw else g; q=np.where(g>99); g=g[q[0].min():q[0].max()+1,q[1].min():q[1].max()+1]; g=cv2.resize(g,(W,H),interpolation=cv2.INTER_AREA); e=abs((g>127).sum()-C.sum()*.92)
        if best is None or e<best[0]: best=(e,g)
    M=np.zeros((h,w),np.uint8); M[Y0:Y1,X0:X1]=best[1]; N=M>127; sn=DT(N)-DT(~N)
    pr=np.array([A[np.abs(sd-k)<=.6].mean() if (np.abs(sd-k)<=.6).sum()>4 else np.nan for k in range(-24,13)]); ok=~np.isnan(pr); pr=np.interp(np.arange(37),np.where(ok)[0],pr[ok]); pr[0]=0
    al=np.interp(sn,np.arange(-24,13),pr); v=A>mx*.12; ins=sd>=1.5 if (sd>=1.5).sum()>50 else C
    def near(src): _,L=cv2.distanceTransformWithLabels((~src).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); T=np.zeros((L.max()+1,4),np.float32); T[L[src]]=R[src]; return T[L]
    inn=near(ins); pc=np.array([R[(np.abs(sd-k)<=.6)&v][:,:3].mean(0) if ((np.abs(sd-k)<=.6)&v).sum()>4 else [np.nan]*3 for k in range(-24,3)])
    for c in range(3): k=~np.isnan(pc[:,c]); pc[:,c]=np.interp(np.arange(27),np.where(k)[0],pc[k,c])
    out=np.stack([np.interp(sn,np.arange(-24,3),pc[:,c]) for c in range(3)],2); u=np.clip((sn+.5)/2,0,1)[...,None]; out=out*(1-u)+inn[...,:3]*u
    tx=np.clip(inn[...,3]/max(1,A[ins].mean()),.6,1.2); al=al*np.where(sn>0,tx,1); al[al<3]=0; o=np.dstack([out,al]); o[al==0]=0; a[y0:y1,x0:x1]=np.clip(np.rint(o),0,255).astype(np.uint8)
def draw(a,box,t,opt=''):
    """a: RGBA uint8 배열(제자리 수정)"""
    O=opt.split(); x0,y0,x1,y1=box
    if 'P' in O: from PIL import Image as I_; a[:]=np.asarray(I_.open('work/tr/img/png/'+t+'.png').convert('RGBA')); return 0   # 미리 만든 그림으로 통째 교체
    if 'A' in O: return label(a,box,t,O)
    if 'L' in O: return logo(a,t,O)
    if 'G' in O: return brush(a,box,t,O)
    if 'B' not in O: clean(a,box)
    R=a[y0:y1,x0:x1].astype(float); A=R[...,3:]/255; h,w=R.shape[:2]
    if 'B' in O:
        e=[int(q[1:]) for q in O if q[0]=='e']; e=e[0] if e else 2
        l=np.median(R[:,:e],1); r=np.median(R[:,-e:],1); u=np.linspace(0,1,w)[None,:,None]; bg=l[:,None]*(1-u)+r[:,None]*u
        d=np.abs(R-bg)[...,:3].max(2); V=R[...,:3]@LU if 'D' not in O else 255-R[...,:3]@LU
        V=np.where(d>12,V,V.min())
    else:
        bg=np.zeros_like(R); V=(R[...,:3]@LU)*A[...,0]
        if 'D' in O: V=np.where(A[...,0]>.75*A.max(),255-R[...,:3]@LU,0)
    if 'X' in O: V=R[...,:3].max(2)*A[...,0]
    if 'S' in O: V=(R[...,:3].max(2)-R[...,:3].min(2))*A[...,0]
    th=[int(q[1:]) for q in O if re.fullmatch(r't\d+',q)]
    if th: th=th[0]
    else:
        v=np.clip(V,0,255).astype(np.uint8); q=v[v>25] if (v>25).sum()>20 else v; th=cv2.threshold(q.reshape(-1,1),0,255,cv2.THRESH_BINARY|cv2.THRESH_OTSU)[0]; 
        if 'D' not in O: th=min(th,170)
    core=V>th
    op=next((int(q[1:]) for q in O if re.fullmatch(r'p\d',q)),0); sd=next((int(q[1:]) for q in O if re.fullmatch(r'q\d',q)),0)
    if op: K=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(op,op)); core=cv2.morphologyEx(core.astype(np.uint8),cv2.MORPH_OPEN,K)>0
    if 'M' in O:
        G=next((q for q in O if q[0]=='g' and len(q)==7),0)
        if G: bg[...,:3]=[int(G[1:][i:i+2],16) for i in(0,2,4)]; bg[...,3]=255
        a[y0:y1,x0:x1]=np.clip(bg,0,255).astype(np.uint8); return label(a,box,t,O)
    if not core.any(): raise SystemExit(('글자 없음',box,t))
    ys=np.where(core.any(1))[0]; xs=np.where(core.any(0))[0]; cy0,cy1,cx0,cx1=ys[0],ys[-1]+1,xs[0],xs[-1]+1; H=cy1-cy0
    # 배우기: 줄별 글자색(안쪽 우선), 거리별 바깥색(미리 곱한 RGBA)
    inn=cv2.erode(core.astype(np.uint8),np.ones((2,2),np.uint8))>0; col=np.zeros((h,4)); ok=[]
    for y in range(cy0,cy1):
        m=inn[y] if inn[y].sum()>2 else core[y]
        if m.any(): v=V[y][m]; q=R[y][m][v>=np.percentile(v,60)]; col[y]=q.mean(0); ok.append(y)
    # 맨 위·아래 줄은 번진 색이라 안쪽 줄 색을 씀
    if len(ok)>6: e=max(1,len(ok)//10); col[ok[:e]]=col[ok[e]]; col[ok[-e:]]=col[ok[-e-1]]
    for c in range(4): col[:,c]=np.interp(np.arange(h),ok,col[ok,c])
    if 'm' in O: col=cv2.GaussianBlur(np.concatenate([col[cy0:cy0+1].repeat(9,0),col[cy0:cy1],col[cy1-1:cy1].repeat(9,0)]),(1,0),sigmaX=.1,sigmaY=4)[9:-9]; col=np.concatenate([col[:1].repeat(cy0,0),col,col[-1:].repeat(h-cy1,0)])
    big=cv2.resize(core.astype(np.uint8)*255,(w*S,h*S),interpolation=cv2.INTER_CUBIC)>127
    D=cv2.distanceTransform((~core).astype(np.uint8),cv2.DIST_L2,5); P=np.concatenate([R[...,:3]*A,R[...,3:]],2) if 'B' not in O else R
    ok2=np.ones((h,w),bool)
    if sd:
        _,lb=cv2.distanceTransformWithLabels((~core).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); yy,xx=np.where(core); ly=np.zeros(lb.max()+1,int); lx=ly.copy(); ly[lb[yy,xx]]=yy; lx[lb[yy,xx]]=xx; gy,gx=np.mgrid[:h,:w]; ok2=(ly[lb]>=gy)&(lx[lb]>=gx)
    md=9 if H<40 or sd else 16; pr=np.zeros((md*2+1,4)); 
    for k in range(md*2+1):
        m=(np.abs(D-k/2)<=.3)&~core&ok2
        pr[k]=P[m].mean(0) if m.sum()>=3 else (pr[k-1] if k and k<4 else 0)
    if 'B' not in O:
        for k in range(1,md*2+1): pr[k]=pr[k] if pr[k][3]>3 else 0
        pr[-1]=0; pr[-2]*=.35; pr[-3]*=.7
        pr[0]=pr[1]=pr[2]; e=int(pr[2:7,3].argmax())+2
        for k in range(e+1,md*2+1):
            if pr[k][3]>pr[k-1][3]*1.02 or pr[k][3]<8: pr[k:]=0; break
    if 'n' in O: a[y0:y1,x0:x1]=np.clip(bg,0,255).astype(np.uint8); return
    # 한글 모양 고르기
    px=[float(q[1:]) for q in O if re.fullmatch(r'h[\d.]+',q)]; px=px[0] if px else H/(1+1.25*t.count('\\n'))*(1 if '\\n' not in t else 1.0); sh=.2 if 'i' in O else 0
    ww=[int(q[1]) for q in O if re.fullmatch(r'w\d',q)]; so=stroke(core)
    if not ww: ww=[min(range(2,5),key=lambda k:abs(stroke(cv2.resize(glyphs(t,k,px,sh),None,fx=1/S,fy=1/S,interpolation=cv2.INTER_AREA)>127)-so))]
    ml=max(0,w-(cx1-cx0)); pad=min(cx0,w-cx1); aw=w-2*min(pad,3); kmin=([int(q[1:]) for q in O if re.fullmatch(r'k\d+',q)] or [78])[0]/100
    g=glyphs(t,ww[0],px,sh)
    if g.shape[1]>aw*S:
        sx=aw*S/g.shape[1]
        if sx<kmin: px*=sx/kmin; g=glyphs(t,ww[0],px,sh); sx=min(1,aw*S/g.shape[1])
        g=cv2.resize(g,(int(g.shape[1]*sx),g.shape[0]),interpolation=cv2.INTER_AREA)
    elif g.shape[1]<(cx1-cx0)*S: g=cv2.resize(g,(int(min((cx1-cx0)*S,g.shape[1]*1.12)),g.shape[0]),interpolation=cv2.INTER_LINEAR)
    gh,gw=g.shape; c=(cx0+cx1)/2*S; X=int(cx0*S if 'l' in O else cx1*S-gw if 'r' in O else c-gw/2); X=min(max(X,min(pad,3)*S),w*S-gw-min(pad,3)*S); X=max(0,X); Y=max(min(cy0,1)*S,min(int((cy0+cy1)/2*S-gh/2),h*S-gh))
    M=np.zeros((h*S,w*S),np.uint8); g=g[:h*S,:w*S]; M[Y:Y+g.shape[0],X:X+g.shape[1]]=g
    cov=cv2.resize(M.astype(np.float32)/255,(w,h),interpolation=cv2.INTER_AREA)[...,None]
    dd=cv2.distanceTransform((M<128).astype(np.uint8),cv2.DIST_L2,5)/S; dd=cv2.resize(dd,(w,h),interpolation=cv2.INTER_AREA)
    kk=np.clip(dd*2,0,md*2); lo=np.floor(kk).astype(int); hi=np.minimum(lo+1,md*2); fr=(kk-lo)[...,None]
    if 'B' in O:
        ot=pr[lo]*(1-fr)+pr[hi]*fr; lim=np.clip(1.6-dd,0,1)[...,None]; ot=ot*lim+bg*(1-lim); cp=bg.copy(); ot=np.where(dd[...,None]<2,ot,cp)
    else: ot=pr[lo]*(1-fr)+pr[hi]*fr
    ym=np.interp(np.linspace(0,1,g.shape[0]//S+1),[0,1],[cy0,cy1-1]); cc=np.zeros((h,4))
    for y in range(h): cc[y]=col[int(np.clip(round(cy0+(y-Y/S)*(H-1)/max(1,gh/S-1)),cy0,cy1-1))]
    f=cc[:,None].repeat(w,1)
    if 'B' in O: out=f*cov+ot*(1-cov); out[...,3]=out[...,3] if 'T' in O else np.maximum(R[...,3],bg[...,3])
    else:
        fp=np.concatenate([f[...,:3]*f[...,3:]/255,f[...,3:]],2); o=fp*cov+ot*(1-cov)
        if sd:
            e=max([k for k in range(md*2+1) if pr[k][3]>100] or [4])/2; m=(D>e+1)&(R[...,3]>40)&~ok2; sc=np.median(R[m],0) if m.sum()>20 else np.array([40,25,80,200.]); T=np.zeros((h,w),np.float32); q=np.clip(e+.5-dd,0,1); T[sd:,sd:]=q[:-sd,:-sd]; sp=np.concatenate([sc[:3]*sc[3]/255,sc[3:]])[None,None]*T[...,None]; o=o+sp*(1-o[...,3:]/255)
        al=np.maximum(o[...,3:],1e-3); out=np.concatenate([o[...,:3]*255/al,o[...,3:]],2)
        out[o[...,3]<3]=0
    a[y0:y1,x0:x1]=np.clip(np.rint(out),0,255).astype(np.uint8)
def untile(q,w,h,bw,bh):
    W=-(-w//bw)*bw; H=-(-h//bh)*bh; f=np.zeros((H,W)+q.shape[2:],q.dtype); f[:h,:w]=q; return f.reshape((H//bh,bh,W//bw,bw)+q.shape[2:]).swapaxes(1,2)
def encode(b,t,old,new):
    """bytearray b 에 바뀐 픽셀만 써넣음. 돌려주는 값: 색 오차 평균"""
    w,h,d=t[2],t[3],t[10]; ch=(old!=new).any(2)
    if not ch.any(): return 0
    if t[7]==3:
        q=untile(new,w,h,4,4).reshape(-1,16,4); o=np.empty((len(q),64),np.uint8); o[:,0:32:2]=q[...,3]; o[:,1:32:2]=q[...,0]; o[:,32::2]=q[...,1]; o[:,33::2]=q[...,2]; b[d:d+o.size]=o.tobytes(); return 0
    W=-(-w//8)*8; H=-(-h//4)*4; I=txd._tile(np.frombuffer(bytes(b),np.uint8,W*H,d),W,H,8,4).copy(); P=txd.pal(bytes(b),t).astype(float); g=abs(t[9]-t[8])//2 if t[7]&15==4 else 256; n=min(256,g if g>=16 else 256); P=P[:n]
    N=new[ch].astype(float); N[N[:,3]<2]=0; pm=lambda c:np.concatenate([c[:,:3]*c[:,3:]/255,c[:,3:]*1.2],1); Np=pm(N); u,iv,cn=np.unique(np.rint(Np),axis=0,return_inverse=True,return_counts=True)
    keep=np.bincount(I[:h,:w][~ch],minlength=256)[:n]   # 바뀌지 않는 픽셀이 쓰는 색
    dist=lambda A,B:((A[:,None]-B[None])**2).sum(2)
    er=lambda:float(np.sqrt(dist(u,pm(P)).min(1))[iv].mean())
    if t[7]&15==4 and er()>4:
        # 남는 색 자리를 비우고(안 쓰는 색 -> 거의 같은 색끼리 합치기) 새 글자에 필요한 색을 넣음
        free=[i for i in range(n) if keep[i]==0]; want=24
        if len(free)<want:
            Q=pm(P); D2=dist(Q,Q); D2[np.arange(n),np.arange(n)]=1e9; D2[free]=1e9; D2[:,free]=1e9
            while len(free)<want:
                i,j=np.unravel_index((D2*np.minimum(keep[:,None],400)).argmin(),D2.shape)
                if D2[i,j]>150: break
                m=(I==i); m[:h,:w]&=~ch; I[m]=j; keep[j]+=keep[i]; keep[i]=0; free.append(int(i)); D2[i]=1e9; D2[:,i]=1e9
        if free:
            fixed=pm(P)[keep>0]; Uw=u.copy(); wt=cn.astype(float); C=[]
            dm=dist(Uw,fixed).min(1) if len(fixed) else np.full(len(Uw),1e9)
            for _ in range(min(len(free),64 if keep.sum()>50 else 250)):   # 가장 크게 어긋나는 색부터
                k=int((dm*np.sqrt(wt)).argmax())
                if dm[k]<9: break
                C.append(Uw[k]); dm=np.minimum(dm,((Uw-Uw[k])**2).sum(1))
            for i,c in zip(free,C): al=c[3]/1.2; P[i]=np.clip(np.rint([*(c[:3]*255/max(al,1)),al]),0,255)
            p1=np.frombuffer(bytes(b),np.uint8,2*n,t[8]).reshape(n,2).copy(); p2=np.frombuffer(bytes(b),np.uint8,2*n,t[9]).reshape(n,2).copy(); q=P.astype(np.uint8); p1[:n,1]=q[:,0]; p1[:n,0]=q[:,1]; p2[:n,1]=q[:,2]; p2[:n,0]=q[:,3]; b[t[8]:t[8]+2*n]=p1.tobytes(); b[t[9]:t[9]+2*n]=p2.tobytes()
    ix=dist(u,pm(P)).argmin(1); I[:h,:w][ch]=ix[iv.ravel()].astype(np.uint8); b[d:d+W*H]=untile(I,W,H,8,4).tobytes(); return er()
def specs():
    r={}
    for p in sorted(glob.glob('work/tr/img/*.txt')):
        for l in open(p,encoding='utf8'):
            l=l.rstrip('\n')
            if not l or l[0]==';': continue
            f=l.split('\t')+['']; r.setdefault(f[0],[]).append((tuple(map(int,f[1].split(','))),f[2],f[3] if len(f)>3 else ''))
    return r
