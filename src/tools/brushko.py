"""전투 필살기 연출의 붓글씨 그림 한글화. 원본 글자마다 자리·크기·번짐(가장자리 거리별 색과 투명도)·속 무늬를 재서 한글로 다시 그림.
팔레트와 다른 그림은 그대로 두고 글자 점만 가장 가까운 팔레트 색으로 바꿈. 결과는 work/patch/data/battle/** (원본 zip 은 처음 한 번 work/brush/ 에 꺼내 둠)"""
import sys,os,json,numpy as np; sys.path.insert(0,'tools/py'); import zko,txd
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage as nd
G=lambda s:[(c,)+tuple(map(int,r.split('/')[0].split(',')))+(tuple(map(int,r.split('/')[1].split(','))) if '/' in r else None,) for c,r in (x.split(':') for x in s.split())]   # 글자:원본 칸[/새 글자 자리]
OU='왕:152,2,216,62 자:143,60,214,124 지:160,126,212,162/160,130,206,176 풍:54,88,186,212/56,96,142,206 동:314,2,380,69 방:318,74,374,132 불:234,68,320,138/236,74,312,136 패:232,132,344,216'
OS='왕:92,212,124,244 자:86,242,122,281 지:94,281,122,296/95,283,120,306 풍:40,256,108,318/43,260,88,316 동:176,212,210,246 방:179,246,208,278 불:140,246,178,280/142,249,176,278 패:134,280,194,320 왕:266,222,298,250 자:260,250,296,288 지:269,288,296,302/270,290,295,312 풍:214,266,284,326/217,270,264,324 동:350,220,382,254 방:352,254,380,288 불:314,252,350,290/316,255,349,287 패:306,290,364,328'
T={('oujyanokaze.txd',36):[('shadow',OU),('flat',OS)],('oujyanokaze.txd',34):[('edge',OU),('flat',OS)],
('05250_RC_2.txd',36):[('blue','진:4,16,98,100 호:4,112,94,196 접:4,204,96,288 검:4,294,92,380 유:104,206,194,290 성:102,298,196,380')],
('05440_Hit_3.txd',36):[('flat','동:0,2,30,30 서:31,2,62,30 북:63,2,96,30 남:97,2,128,30 중:0,31,30,60 앙:31,31,64,60 불:2,62,98,162 패:112,60,212,162')],
('05440_SsD_1.txd',36):[('flat','강:194,292,280,374 호:290,292,376,376')],('05440_SsD_2.txd',36):[('flat','취:8,290,100,382 무:106,290,181,382 재:188,290,278,382 현:284,289,376,378')],
('jyuuni_01.txd',36):[('flat','십:3,3,63,63 이:68,3,127,41 왕:133,3,189,51 패:258,3,315,66 방:196,3,253,58 대:318,3,372,60 차:3,70,63,150'),('flat','십:72,52,116,96 이:130,56,170,88 왕:184,66,222,102 방:238,76,278,118 패:290,74,332,120 대:72,108,110,150 차:130,98,170,152')],
('STK_2P_efe_masta.txd',36):[('flat','경:254,2,325,78')],('stk_masta_01.txd',36):[('shadow','경:174,290,248,378')],
('09070_srz_mat3_c2_efe_03.txd',36):[('ink','성:4,2,98,98 룡:100,2,209,102 참:210,2,316,126'),('flat','성:8,102,64,162 룡:76,108,140,172 참:6,172,66,246 룡:154,126,234,208 참:244,126,320,220 성:72,182,148,260'),('auto','성:2,252,64,320 룡:65,258,131,326 참:149,208,214,294')],
('glenn_at1_03.txd',36):[('ink','대:4,6,92,82 홍:98,2,192,86 련:192,2,282,94 참:284,2,370,98'),('auto','대:2,84,84,160 홍:100,88,188,168 련:204,96,282,180 참:300,100,380,186'),('flat','대:6,164,96,244 홍:104,176,198,258 련:6,256,94,346 참:104,268,190,362')],
('09081_word.txd',36):[('ink','쌍:4,2,114,79 호:4,80,108,183 파:4,184,114,278 인:4,278,100,370'),('auto','파:116,2,208,82 호:212,2,297,84 인:300,2,382,82 쌍:112,188,202,254'),('flat','파:116,88,208,168 호:212,88,297,174 인:300,88,382,168 쌍:102,278,194,348')],
('0909_sbs_moji_01.txd',36):[('ink','선:0,2,92,67 풍:0,67,94,130 폭:2,130,88,197 렬:0,197,80,273 충:4,273,94,346'),('auto','폭:94,134,170,200 렬:96,208,160,276 충:94,286,176,356'),('flat','선:92,2,186,67 풍:92,67,188,133 폭:188,2,276,80 렬:188,82,260,166 충:178,172,272,252 풍:182,258,276,330 선:278,228,372,306')],
('09090_drz_moji_01.txd',36):[('ink','선:0,2,92,67 풍:0,67,94,130 대:4,130,90,195 열:0,196,74,269 참:6,269,90,350'),('auto','대:94,132,170,200 열:94,210,162,274 참:98,284,174,362'),('flat','선:90,2,184,67 풍:92,67,184,131 대:192,2,280,78 열:184,84,262,164 참:180,170,266,256 풍:180,258,276,330 선:278,228,372,306')]}
S=6; F=ImageFont.truetype('SeoulHangangEB.ttf',400)
def glyph(c,w,h,ink,seed,slant=.10):
    """글자 몸을 w x h 칸에 꽉 차게(찌그러짐은 1.45배까지) 그린 S배 마스크. 가로획이 오른쪽 위로 들리는 붓글씨 기울기"""
    b=F.getbbox(c); g=Image.new('L',(b[2]-b[0]+40,b[3]-b[1]+160)); ImageDraw.Draw(g).text((20-b[0],80-b[1]),c,font=F,fill=255,stroke_width=9,stroke_fill=255)
    g=g.transform(g.size,Image.AFFINE,(1,0,0,slant,1,-slant*g.width/2),Image.BICUBIC); g=g.crop(g.getbbox()); W,H=w*S,h*S; r=(W/H)/(g.width/g.height)
    if r>1.45: W=int(W*1.45/r)
    if r<1/1.45: H=int(H*r*1.45)
    g=np.asarray(g.resize((W,H),Image.LANCZOS),float)/255
    if ink:                                                                                      # 마른 붓 느낌: 가장자리를 잘게 흔듦
        R=np.random.default_rng(seed); n=nd.gaussian_filter(R.normal(size=(H,W)),(S*.7,S*2.6)); n/=n.std(); e=nd.gaussian_filter(g,S*.35); g=((e+n*.13)>.5).astype(float)
    m=np.zeros((h*S,w*S)); y,x=(h*S-H)//2,(w*S-W)//2; m[y:y+H,x:x+W]=g; return m
def sdf(m): return np.where(m,nd.distance_transform_edt(m)-.5,.5-nd.distance_transform_edt(~m))    # 안쪽이 +
def redo(a,k,rects):
    a=a.copy(); src=a.astype(float); out=[]
    for c,x0,y0,x1,y1,nb in rects:
        p=src[y0:y1,x0:x1]; al=p[...,3]; top=np.percentile(al[al>al.max()*.5],70); L=p[...,:3].mean(2)
        if k in('shadow',): core=(al>120)&(L<90)
        elif k=='edge': core=al>60
        elif k=='blue': core=(al>120)&(p[...,0]<120)
        else: core=al>top*.5
        lb,n=nd.label(core,np.ones((3,3)))
        if n>1:
            z=nd.sum(core,lb,range(1,n+1)); core=np.isin(lb,[i+1 for i in range(n) if z[i]>max(4,.004*z.sum())])
        out.append((c,x0,y0,x1,y1,p.copy(),core,top,nb))
    R=np.zeros(a.shape[:2],bool)
    for _,x0,y0,x1,y1,_ in rects: a[y0:y1,x0:x1]=0; R[y0:y1,x0:x1]=1
    if k!='edge':                                                                                # 칸 바로 밖에 남은 글자 부스러기
        lb,n=nd.label(src[...,3]>0,np.ones((3,3))); near=nd.binary_dilation(R,iterations=3); I=range(1,n+1); z=nd.sum(np.ones_like(lb),lb,I); inn=nd.sum(R,lb,I); nr=nd.sum(near,lb,I)
        a[np.isin(lb,[i+1 for i in range(n) if inn[i]>.6*z[i] or (z[i]<14 and nr[i]>0)])]=0
    for c,x0,y0,x1,y1,p,core,top,nb in out:
        ys,xs=core.nonzero(); X0,Y0,X1,Y1=xs.min(),ys.min(),xs.max()+1,ys.max()+1; h,w=core.shape
        if nb: X0,Y0,X1,Y1=nb[0]-x0,nb[1]-y0,nb[2]-x0,nb[3]-y0; e=max(0,Y1+3-h); p=np.pad(p,((0,e),(0,0),(0,0))); core=np.pad(core,((0,e),(0,0))); h+=e; y1+=e
        g=glyph(c,X1-X0,Y1-Y0,k=='ink',ord(c)); m=np.zeros((h*S,w*S)); m[Y0*S:Y1*S,X0*S:X1*S]=g; hi=m>.5
        cov=m.reshape(h,S,w,S).mean((1,3)); q=np.zeros((h,w,4))
        if k in('shadow','edge'):                                                                # 검은 글자 + 오른쪽 아래로 2점 밀린 흰 테
            s=np.zeros_like(cov); s[2:,2:]=cov[:-2,:-2]; wh=np.clip(s-cov,0,1)
            if k=='edge': q[...,:3]=255; q[...,3]=wh*255
            else: A=np.clip(cov+wh,0,1); q[...,:3]=(wh/np.maximum(A,1e-6))[...,None]*255; q[...,3]=A*255
        else:
            d0=sdf(core); d1=(sdf(hi)/S).reshape(h,S,w,S).mean((1,3)); al=p[...,3]; B=np.arange(-14,9.01,1.); P=[];C=[]
            for b in B:
                sel=np.abs(d0-b)<=.75; P.append(al[sel].mean() if sel.any() else (0 if b<0 else np.nan)); u=al[sel]; C.append((p[...,:3][sel]*u[:,None]).sum(0)/u.sum() if sel.any() and u.sum()>0 else [np.nan]*3)
            P=np.array(P,float); C=np.array(C,float); f=lambda v:np.interp(B,B[~np.isnan(v)],v[~np.isnan(v)]); P=f(P); i0=int((B==0).argmax()); P[:i0+1]=np.minimum.accumulate(P[:i0+1][::-1])[::-1]; P*=np.clip((B+14)/5,0,1); C=np.stack([f(C[:,i]) for i in range(3)],1)
            q[...,3]=np.interp(d1,B,P); q[...,:3]=np.stack([np.interp(d1,B,C[:,i]) for i in range(3)],-1)
            deep=core&(d0>=min(2.,np.percentile(d0[core],60))); i=nd.distance_transform_edt(~deep,return_distances=False,return_indices=True); tx=p[i[0],i[1]]   # 속 무늬: 가까운 원본 글자 점을 부드럽게 이음
            if k=='flat': tx=np.broadcast_to(np.concatenate([np.median(p[deep][:,:3],0),[np.percentile(p[deep][:,3],60)]]),p.shape)
            else: tx=nd.gaussian_filter(tx,(1.6,1.6,0)); tx=tx if k=='ink' else np.where(deep[...,None],.6*p+.4*tx,tx)
            t=np.clip((d1+.5)/2,0,1)[...,None]; q[...,:3]=q[...,:3]*(1-t)+tx[...,:3]*t; q[...,3]=np.where(d1>1,tx[...,3]*t[...,0]+q[...,3]*(1-t[...,0]),q[...,3]); q[q[...,3]<3]=0
        o=a[y0:y1,x0:x1]; r=np.clip(np.round(q),0,255).astype(np.uint8); u=r[...,3]>=o[...,3]; o[u]=r[u]
    return a
def put(b,t,new,old):
    """바뀐 점만 가장 가까운 팔레트 번호로(투명도를 곱한 색으로 비교)"""
    P=txd.pal(b,t).astype(float); pm=lambda v:np.concatenate([v[:,:3]*v[:,3:]/255,v[:,3:]*1.5],1); w,h=t[2],t[3]; ch=(new!=old).any(2)
    U,inv=np.unique(new[ch],axis=0,return_inverse=True); PP=pm(P); ix=((pm(U.astype(float))[:,None]-PP)**2).sum(2).argmin(1)[inv.ravel()]
    raw=np.frombuffer(b,np.uint8,w*h,t[10]).copy(); im=raw.reshape(h//4,w//8,4,8).swapaxes(1,2).reshape(h,w).copy(); im[ch]=ix
    b=bytearray(b); b[t[10]:t[10]+w*h]=im.reshape(h//4,4,w//8,8).swapaxes(1,2).tobytes(); b=bytes(b); return b
_c={}
def conv(name,d):
    t=txd.ents(d)[0]; key=(name,t[7])
    if key not in T: return None
    h=hash(d)
    if h not in _c:
        a=txd.decode(d,t).copy(); o=a
        for k,s in T[key]: a=redo(a,'auto' if k=='grey' else k,G(s))
        _c[h]=put(d,t,a,o)
    return _c[h]
def main():
    Z=json.load(open('work/brush/list.json',encoding='utf-8')); n=0
    for p in Z:
        E,eo=zko.read(open('work/brush/'+p.replace('/','~'),'rb').read()); new={}
        for x in E:
            f=x[1].decode('cp932')
            if any(f==k[0] for k in T): v=conv(f,zko.get(x)); new.update({x[1]:v} if v else {})
        assert new,p; o='work/patch/'+p; os.makedirs(os.path.dirname(o),exist_ok=True); open(o,'wb').write(zko.write(E,eo,new)); n+=len(new)
    print('붓글씨 그림',len(_c),'종 / zip',len(Z),'개')
if __name__=='__main__': main()
