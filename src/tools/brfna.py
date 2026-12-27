"""brfna 글꼴 해독. load(b)->dict"""
import struct,sys,os
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numba as nb
@nb.njit(cache=True)
def _hd(b,p,n):
    o=np.zeros(n,np.uint8); k=0; pos=1
    while k<n:
        v=int(b[p])|int(b[p+1])<<8|int(b[p+2])<<16|int(b[p+3])<<24; p+=4
        for i in range(31,-1,-1):
            bit=(v>>i)&1; nd=int(b[4+pos]); nx=(pos&~1)+(nd&63)*2+2+bit
            if nd&(0x80>>bit):
                o[k]=b[4+nx]; k+=1; pos=1
                if k>=n: break
            else: pos=nx
    return o
def huf8_dec(b):
    assert b[0]==0x28,hex(b[0]); n=b[1]|b[2]<<8|b[3]<<16
    return _hd(np.frombuffer(bytes(b)+b'\0'*8,np.uint8),4+(b[4]+1)*2,n).tobytes()
def huf8_enc(d):
    """0x28 허프만. 트리 오프셋 제한(6비트)을 만족하도록 배치"""
    import heapq
    from collections import Counter
    C=Counter(d)
    if len(C)==1: C[(d[0]+1)&255]=0
    h=[(c,i,s) for i,(s,c) in enumerate(sorted(C.items()))]; heapq.heapify(h); k=1000
    while len(h)>1:
        a=heapq.heappop(h); b=heapq.heappop(h); heapq.heappush(h,(a[0]+b[0],k,(a[2],b[2]))); k+=1
    root=h[0][2]
    # 배치: 노드쌍을 칸에 놓기. 각 내부노드의 자식쌍 위치 - 부모쌍 위치 -1 <= 63
    tree=bytearray(1024); codes={}
    def cnt(n): return 1+cnt(n[0])+cnt(n[1]) if isinstance(n,tuple) else 0
    # slot = 쌍 번호. 0번 쌍은 (크기,root)
    pend=[(root,1,'')]; slot=1; order=[]
    # 가장 오래된 것의 거리가 차면 우선, 아니면 작은 서브트리(깊이우선)
    while pend:
        rem=len(pend)
        old=min(pend,key=lambda x:x[1])
        cand=min(pend,key=lambda x:cnt(x[0]))
        # 대기 노드 전부를 63칸 안에 배치 가능해야 함
        pend2=[x for x in pend if x is not cand]
        srt=sorted(pend2+([(0,slot*2,'')]*sum(isinstance(c,tuple) for c in cand[0])),key=lambda x:x[1])
        ok=all((slot+1+i)-(x[1]>>1)-1<=63 for i,x in enumerate(srt))
        if not ok: cand=old
        pend.remove(cand); n,pos,code=cand
        off=slot-(pos>>1)-1; assert 0<=off<=63,off
        fl=0
        for j in (0,1):
            c=n[j]; q=slot*2+j
            if isinstance(c,tuple): pend.append((c,q,code+str(j)))
            else: tree[q]=c; codes[c]=code+str(j); fl|=0x80>>j
        tree[pos]=off|fl; slot+=1
    ts=slot*2
    while ts%4: ts+=2
    tree[0]=ts//2-1
    s=''.join(codes[x] for x in d); s+='0'*(-len(s)%32)
    body=b''.join(struct.pack('<I',int(s[i:i+32],2)) for i in range(0,len(s),32))
    return bytes([0x28,len(d)&255,len(d)>>8&255,len(d)>>16])+bytes(tree[:ts])+body
def blocks(b):
    h=struct.unpack_from('>H',b,12)[0]; n=struct.unpack_from('>H',b,14)[0]; p=h; r=[]
    for _ in range(n):
        m=b[p:p+4]; s=struct.unpack_from('>I',b,p+4)[0]; r.append((m,p,s)); p+=s
    return r
def cmap(b):
    M={}
    for m,p,s in blocks(b):
        if m!=b'CMAP': continue
        c0,c1,ty,_,nx=struct.unpack_from('>HHHHI',b,p+8)
        if ty==0:
            f=struct.unpack_from('>H',b,p+20)[0]
            for c in range(c0,c1+1): M[c]=f+c-c0
        elif ty==1:
            for c in range(c0,c1+1):
                g=struct.unpack_from('>H',b,p+20+2*(c-c0))[0]
                if g!=0xFFFF: M[c]=g
        else:
            k=struct.unpack_from('>H',b,p+20)[0]
            for i in range(k):
                c,g=struct.unpack_from('>HH',b,p+22+4*i); M[c]=g
    return M
