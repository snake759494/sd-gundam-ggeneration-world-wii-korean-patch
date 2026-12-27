"""TXD(그림 묶음) 읽기. ents(bytes)->[(번호,이름,w,h,w2,h2,npal,fmt,pal1,pal2,data,end)]"""
import struct,sys
def ents(b):
    base=16; p,n=struct.unpack_from('>2I',b,20); 
    r=[]
    for i in range(n):
        o=p+32*i; nm,w,h,w2,h2,np_,z,f,p1,p2,d,e=struct.unpack_from('>I6HI4I',b,o)
        try: s=b[nm:b.index(b'\0',nm)].decode('cp932')
        except Exception: s='?'
        r.append((i,s,w,h,w2,h2,np_,f,p1,p2,d,e))
    return r
if __name__=='__main__':
    import glob; from collections import Counter,defaultdict
    C=Counter(); ex=defaultdict(list); bad=[]
    for p in glob.glob('work/x/data/**/*.txd',recursive=True):
        b=open(p,'rb').read()
        if b[:4]!=b'SSHT' or b[12:16]!=b'\0TXD': bad.append((p,b[:16])); continue
        try:
            for t in ents(b):
                k=(t[7],t[6]>0,round((t[11]-t[10])/max(1,t[2]*t[3]),2),struct.unpack_from('>I',b,16)[0]); C[k]+=1; ex[k].append((p[12:],t[:8]))
        except Exception as e: bad.append((p,str(e)))
    for k,n in C.most_common(): print(n,k,ex[k][0])
    print(len(bad),bad[:5])
import numpy as np
def _tile(a,w,h,bw,bh):
    W=-(-w//bw)*bw; H=-(-h//bh)*bh; return a.reshape((H//bh,W//bw,bh,bw)+a.shape[1:]).swapaxes(1,2).reshape((H,W)+a.shape[1:])[:h,:w]
def pal(b,t):
    """RGBA 팔레트 256색"""
    N=16 if t[7]&16 else 256; Z=np.zeros((256-N,2),np.uint8); rd=lambda o:np.concatenate([np.frombuffer(b,np.uint8,2*N,o).reshape(N,2),Z])
    p1=rd(t[8])
    if t[7]&15==4: p2=rd(t[9]); return np.stack([p1[:,1],p1[:,0],p2[:,1],p2[:,0]],1)
    v=(p1[:,0].astype(int)<<8)|p1[:,1]   # 단일 팔레트
    return np.stack([(v>>8)&255,(v>>8)&255,(v>>8)&255,v&255],1).astype(np.uint8)
def decode(b,t):
    w,h,d=t[2],t[3],t[10]
    if t[7]==3:
        W=-(-w//4)*4; H=-(-h//4)*4; a=np.frombuffer(b,np.uint8,W*H*4,d).reshape(-1,64); q=np.empty((len(a)*16,4),np.uint8)
        q[:,3]=a[:,0:32:2].ravel(); q[:,0]=a[:,1:32:2].ravel(); q[:,1]=a[:,32::2].ravel(); q[:,2]=a[:,33::2].ravel()
        return _tile(q,w,h,4,4)
    if t[7]&16:                                                              # 16색: 4비트, 8x8 타일
        W=-(-w//8)*8; H=-(-h//8)*8; a=np.frombuffer(b,np.uint8,W*H//2,d); return pal(b,t)[_tile(np.stack([a>>4,a&15],1).ravel(),w,h,8,8)]
    W=-(-w//8)*8; H=-(-h//4)*4
    return pal(b,t)[_tile(np.frombuffer(b,np.uint8,W*H,d),w,h,8,4)]
