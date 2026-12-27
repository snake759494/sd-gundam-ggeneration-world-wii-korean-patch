"""GX 텍스처 고속 코덱(numba). 형식: 0 I4,1 I8,2 IA4,3 IA8,4 RGB565,5 RGB5A3,6 RGBA8,8 C4,9 C8,14 CMPR"""
import numpy as np, numba as nb, struct
BLK = {0:(8,8,32),1:(8,4,32),2:(8,4,32),3:(4,4,32),4:(4,4,32),5:(4,4,32),6:(4,4,64),8:(8,8,32),9:(8,4,32),14:(8,8,32)}
def size(w,h,f):
    a,b,n = BLK[f]; return -(-w//a) * -(-h//b) * n
@nb.njit(cache=True)
def _c16(v, f, o):
    if f == 4:
        o[0]=(v>>11)*255//31; o[1]=((v>>5)&63)*255//63; o[2]=(v&31)*255//31; o[3]=255
    elif f == 5:
        if v & 0x8000: o[0]=((v>>10)&31)*255//31; o[1]=((v>>5)&31)*255//31; o[2]=(v&31)*255//31; o[3]=255
        else: o[0]=((v>>8)&15)*17; o[1]=((v>>4)&15)*17; o[2]=(v&15)*17; o[3]=((v>>12)&7)*255//7
    else:
        o[0]=o[1]=o[2]=v&255; o[3]=v>>8
@nb.njit(cache=True)
def _dec(s, w, h, f, pal, pf):
    o = np.zeros((h, w, 4), np.uint8); p = 0; c = np.zeros((4,4), np.int64)
    bw,bh = (8,8) if f in (0,8,14) else ((8,4) if f in (1,2,9) else (4,4))
    for by in range(0,h,bh):
        for bx in range(0,w,bw):
            if f == 14:
                for q in range(4):
                    sx=bx+(q&1)*4; sy=by+(q>>1)*4
                    a=s[p]<<8|s[p+1]; b=s[p+2]<<8|s[p+3]
                    _c16(a,4,c[0]); _c16(b,4,c[1])
                    for k in range(3):
                        if a>b: c[2,k]=(2*c[0,k]+c[1,k])//3; c[3,k]=(c[0,k]+2*c[1,k])//3
                        else: c[2,k]=(c[0,k]+c[1,k])//2; c[3,k]=c[2,k]
                    c[2,3]=255; c[3,3]=255 if a>b else 0
                    for y in range(4):
                        r=s[p+4+y]
                        for x in range(4):
                            if sy+y<h and sx+x<w: 
                                for k in range(4): o[sy+y,sx+x,k]=c[(r>>(6-2*x))&3,k]
                    p+=8
                continue
            for y in range(bh):
                for x in range(bw):
                    k=y*bw+x; X=bx+x; Y=by+y
                    if X>=w or Y>=h: continue
                    e=o[Y,X]
                    if f==0: v=(s[p+k//2]>>(4 if k%2==0 else 0))&15; e[:]=v*17
                    elif f==1: e[:]=s[p+k]
                    elif f==2: v=s[p+k]; e[0]=e[1]=e[2]=(v&15)*17; e[3]=(v>>4)*17
                    elif f in (3,4,5): _c16(s[p+2*k]<<8|s[p+2*k+1],f,e)
                    elif f==6: e[3]=s[p+2*k]; e[0]=s[p+2*k+1]; e[1]=s[p+32+2*k]; e[2]=s[p+33+2*k]
                    elif f==8: v=(s[p+k//2]>>(4 if k%2==0 else 0))&15; _c16(pal[v],pf,e)
                    elif f==9: _c16(pal[s[p+k]],pf,e)
            p += 64 if f==6 else 32
    return o
PF = {0:3,1:4,2:5}
def decode(b, w, h, f, pal=None, pf=0):
    s = np.frombuffer(bytes(b[:size(w,h,f)]).ljust(size(w,h,f),b'\0'), np.uint8).astype(np.int64)
    pl = np.zeros(256, np.int64)
    if pal is not None: q=np.frombuffer(pal,'>u2')[:256]; pl[:len(q)]=q
    return _dec(s, w, h, f, pl, PF.get(pf,3))
@nb.njit(cache=True)
def _e5(r,g,b,a):
    if a>=240: return 0x8000|((r*31+127)//255)<<10|((g*31+127)//255)<<5|((b*31+127)//255)
    return ((a*7+127)//255)<<12|((r*15+127)//255)<<8|((g*15+127)//255)<<4|((b*15+127)//255)
@nb.njit(cache=True)
def _bc1(px, out, p):
    """16픽셀 블록 하나를 CMPR 4x4로. 끝점 후보를 여럿 시도해 오차가 가장 작은 것을 쓴다."""
    n=0; tr=False
    for i in range(16):
        if px[i,3]<128: tr=True
        else: n+=1
    if n==0:
        out[p:p+4]=0; out[p+4:p+8]=255; return
    m=np.zeros(3); 
    for i in range(16):
        if px[i,3]>=128:
            for k in range(3): m[k]+=px[i,k]
    m/=n; cv=np.zeros((3,3))
    for i in range(16):
        if px[i,3]>=128:
            for a in range(3):
                for b in range(3): cv[a,b]+=(px[i,a]-m[a])*(px[i,b]-m[b])
    ax=np.array([0.3,0.6,0.1])
    for _ in range(6):
        t=np.zeros(3)
        for a in range(3):
            for b in range(3): t[a]+=cv[a,b]*ax[b]
        z=np.sqrt((t*t).sum())
        if z<1e-6: break
        ax=t/z
    lo=1e9; hi=-1e9
    for i in range(16):
        if px[i,3]>=128:
            d=0.0
            for k in range(3): d+=(px[i,k]-m[k])*ax[k]
            lo=min(lo,d); hi=max(hi,d)
    best=1e18; bc0=0; bc1=0; bb=0; pal=np.zeros((4,3))
    for sh in range(4):
        q=(hi-lo)*sh/16.0; ca=0; cb=0
        E=np.zeros((2,3))
        for k in range(3): E[0,k]=min(255.0,max(0.0,m[k]+ax[k]*(hi-q))); E[1,k]=min(255.0,max(0.0,m[k]+ax[k]*(lo+q)))
        c=[int(E[j,0]*31/255+.5)<<11|int(E[j,1]*63/255+.5)<<5|int(E[j,2]*31/255+.5) for j in range(2)]
        for mode in range(2):
            c0=c[0]; c1=c[1]
            if mode==0:
                if tr: continue
                if c0<c1: c0,c1=c1,c0
                if c0==c1:
                    if c1>0: c1-=1
                    else: c0=1
            else:
                if c0>c1: c0,c1=c1,c0
            for j in range(2):
                v=c0 if j==0 else c1
                pal[j,0]=(v>>11)*255//31; pal[j,1]=((v>>5)&63)*255//63; pal[j,2]=(v&31)*255//31
            for k in range(3):
                if mode==0: pal[2,k]=(2*pal[0,k]+pal[1,k])/3; pal[3,k]=(pal[0,k]+2*pal[1,k])/3
                else: pal[2,k]=(pal[0,k]+pal[1,k])/2
            err=0.0; bits=0
            for i in range(16):
                if px[i,3]<128: z=3
                else:
                    be=1e18; z=0
                    for j in range(4-mode):
                        d=0.0
                        for k in range(3): d+=(px[i,k]-pal[j,k])**2
                        if d<be: be=d; z=j
                    err+=be
                bits=bits<<2|z
            if err<best: best=err; bc0=c0; bc1=c1; bb=bits
    out[p]=bc0>>8; out[p+1]=bc0&255; out[p+2]=bc1>>8; out[p+3]=bc1&255
    for j in range(4): out[p+4+j]=(bb>>(24-8*j))&255
@nb.njit(cache=True)
def _enc(im, f, n):
    h,w=im.shape[:2]; o=np.zeros(n,np.uint8); p=0; px=np.zeros((16,4),np.int64)
    bw,bh = (8,8) if f in (0,8,14) else ((8,4) if f in (1,2,9) else (4,4))
    for by in range(0,h,bh):
        for bx in range(0,w,bw):
            if f==14:
                for q in range(4):
                    sx=bx+(q&1)*4; sy=by+(q>>1)*4
                    for i in range(16):
                        e=im[min(h-1,sy+i//4),min(w-1,sx+i%4)]
                        for k in range(4): px[i,k]=e[k]
                    _bc1(px,o,p); p+=8
                continue
            for y in range(bh):
                for x in range(bw):
                    k=y*bw+x; e=im[min(h-1,by+y),min(w-1,bx+x)]; r=np.int64(e[0]);g=np.int64(e[1]);b=np.int64(e[2]);a=np.int64(e[3])
                    if f==0: o[p+k//2]|=((r*15+127)//255)<<(4 if k%2==0 else 0)
                    elif f==1: o[p+k]=r
                    elif f==2: o[p+k]=((a*15+127)//255)<<4|((r*15+127)//255)
                    elif f==3: o[p+2*k]=a; o[p+2*k+1]=r
                    elif f==4: v=((r*31+127)//255)<<11|((g*63+127)//255)<<5|((b*31+127)//255); o[p+2*k]=v>>8; o[p+2*k+1]=v&255
                    elif f==5: v=_e5(r,g,b,a); o[p+2*k]=v>>8; o[p+2*k+1]=v&255
                    elif f==6: o[p+2*k]=a; o[p+2*k+1]=r; o[p+32+2*k]=g; o[p+33+2*k]=b
            p += 64 if f==6 else 32
    return o
def encode(im, f):
    im=np.ascontiguousarray(im).astype(np.uint8); return _enc(im, f, size(im.shape[1],im.shape[0],f)).tobytes()
def tpl(b):
    """[(w,h,fmt,자료오프셋,팔레트바이트,팔레트형식)]"""
    m,n,t=struct.unpack_from('>3I',b,0); assert m==0x0020AF30
    r=[]
    for i in range(n):
        a,p=struct.unpack_from('>2I',b,t+8*i); h,w,f,o=struct.unpack_from('>HHII',b,a); pal=None;pf=0
        if p: c,_,pf,po=struct.unpack_from('>HHII',b,p); pal=b[po:po+2*c]
        r.append((w,h,f,o,pal,pf))
    return r
def tex0(b):
    """brres 안의 모든 TEX0: [(이름,w,h,fmt,자료 절대오프셋,밉 수,PLT0 정보)]"""
    r=[];p=b.find(b'TEX0')
    while p>=0:
        sz,ver=struct.unpack_from('>II',b,p+4)
        if ver in(1,2,3) and 64<=sz<=len(b)-p+64:
            do,no=struct.unpack_from('>ii',b,p+0x10); pal_flag,w,h,f,mip=struct.unpack_from('>IHHII',b,p+0x18)
            e=b.find(b'\0',p+no); r.append((b[p+no:e].decode('latin1'),w,h,f,p+do,mip,pal_flag))
        p=b.find(b'TEX0',p+4)
    return r
def plt0(b):
    r={};p=b.find(b'PLT0')
    while p>=0:
        sz,ver=struct.unpack_from('>II',b,p+4)
        if ver in(1,3) and sz<0x10000:
            do,no,pf,c=struct.unpack_from('>iiIH',b,p+0x10); e=b.find(b'\0',p+no); r[b[p+no:e].decode('latin1')]=(b[p+do:p+do+2*c],pf)
        p=b.find(b'PLT0',p+4)
    return r
