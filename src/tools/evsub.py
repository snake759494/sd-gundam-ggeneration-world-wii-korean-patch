"""연출 장면 자막: work/tr/ev/ev.txt([장면] 다음 줄마다 시작-끝 글, 초는 음성 파일 기준) -> ssas/장면.zip 에 자막 그림과 부품을 덧붙임"""
import sys,os,re,struct,json,numpy as np; sys.path.insert(0,'tools/py'); import ssad,zko,txd
from PIL import Image,ImageDraw,ImageFont
D='work/x/data/'; O='work/patch/data/'; FT='NanumSquareNeo-cBd.ttf'; X=2   # X: 그림 확대 배율(480x272 화면 기준)
def fl(v): return struct.unpack('>I',struct.pack('>f',v))[0]
def cue(t):
    """글 한 장면(최대 두 줄) -> 밝기·투명도"""
    L=t.split('\\n'); S=4; f=ImageFont.truetype(FT,15*X*S); w=int(max(f.getlength(l) for l in L)/S)+8*X; w=-(-w//8)*8; h=(18*len(L)+4)*X; h=-(-h//4)*4; assert w<=920,(t,w)
    a,b=[Image.new('L',(w*S,h*S),0) for _ in'ab']
    for i,l in enumerate(L):
        y=(18*i+15.5)*X*S; ImageDraw.Draw(a).text((w*S/2,y),l,font=f,fill=255,anchor='ms'); ImageDraw.Draw(b).text((w*S/2,y),l,font=f,fill=255,anchor='ms',stroke_width=int(1.4*X*S))
    return [np.asarray(q.resize((w,h),Image.BOX)).astype(float)/255 for q in(a,b)]
def atlas(T):
    C=[cue(t) for t in T]; W=max(c[0].shape[1] for c in C); H=sum(c[0].shape[0] for c in C); assert H<=1024; idx=np.zeros((H,W),np.uint8); R=[]; y=0
    for a,b in C:
        h,w=a.shape; al=np.maximum(a,b); lu=np.where(al>0,a/np.maximum(al,1e-6),0); idx[y:y+h,:w]=(np.rint(al*15)*16+np.rint(lu*15)).astype(np.uint8); R.append((0,w,y,y+h)); y+=h
    v=np.arange(256); return idx,np.stack([(v&15)*17]*3+[(v>>4)*17],1).astype(np.uint8),R
def reloc(body,R): body+=b'\0'*(-len(body)%4); struct.pack_into('>I',body,8,len(body)); return bytes(body)+b'SSHF'+struct.pack('>I',len(R))+struct.pack(f'>{len(R)}I',*sorted(R))
def split(b): r=ssad.W(b,8)[0]; n=ssad.W(b,r+4)[0]; return bytearray(b[:r]),list(ssad.W(b,r+8,n)),b[r+8+4*n:]
def addtxd(b,idx,pal,name):
    B,R,rest=split(b); assert not rest.strip(b'\0'),rest[:20]; p,n=struct.unpack_from('>2I',B,20); al=lambda k:B.extend(b'\0'*(-len(B)%k))
    old=bytes(B[p:p+32*n]); al(4); nm=len(B); B+=name+b'\0'; al(32); p1=len(B); B+=np.stack([pal[:,1],pal[:,0]],1).tobytes(); p2=len(B); B+=np.stack([pal[:,3],pal[:,2]],1).tobytes(); al(32); d=len(B)
    h,w=idx.shape; B+=idx.reshape(h//4,4,w//8,8).swapaxes(1,2).tobytes(); al(4); q=len(B); e=bytearray(old[:32]); struct.pack_into('>I6HI3I',e,0,nm,w,h,w,h,256,struct.unpack_from('>H',old,14)[0],36,p1,p2,d); B+=old+e; struct.pack_into('>2I',B,20,q,n+1)
    r=[x-p+q if p<=x<p+32*n else x for x in R]+[q+32*n+k for k in(0,20,24,28)]; return reloc(B,r)
def addssa(s,pic,R,T):
    """T: [(첫 프레임, 끝 프레임)]"""
    A=ssad.load(s); B,L,rest=split(s); assert not rest.strip(b'\0'); pp,P=A['pp'],A['parts']; n=len(P); z=min(127,5+max([100]+[ssad.F(v) for w in P if w[10] for _,v in ssad.keys(s,w[10])])); N=[]; rl=[x for x in L if not pp<=x<pp+76*n]
    B+=b'\0'*(-len(B)%4); nm=len(B); B+=b'jimaku\0\0'
    def key(K): k=len(B); B.extend(b''.join(struct.pack('>2I',f,v) for f,v in K)); a=len(B); B.extend(struct.pack('>2I',k,len(K))); rl.append(a); return a
    for (l,r,t,b),(f0,f1) in zip(R,T):
        w=[0]*19; w[0]=nm; w[1:8]=[pic,l,r,t,b,(r-l)//2,b-t]; w[8]=pp; w[9]=n-1+len(N)
        w[10]=key([(0,fl(z))]); w[11]=key([(0,fl(240))]); w[12]=key([(0,fl(251))]); w[14]=key([(0,fl(1/X))]); w[15]=key([(0,fl(1/X))]); w[16]=key([(0,fl(1))]); w[17]=key([(0,1),(f0,0)]+([(f1,1)] if f1<A['end'] else [])); N.append(w)
    q=len(B)
    for w in list(map(list,P))+N:
        for k in(0,8,*range(10,19)):
            if w[k]:
                if k==8: w[k]=w[k]-pp+q
                rl.append(len(B)+4*k)
        B+=struct.pack('>19I',*w)
    struct.pack_into('>2I',B,0x20,q,n+len(N)); return reloc(B,rl)
def spec():
    S={}; k=None
    for l in open('work/tr/ev/ev.txt',encoding='utf8').read().split('\n'):
        if m:=re.fullmatch(r'\[(\w+)\]',l.strip()): k=m[1]; S[k]=[]
        elif m:=re.match(r'([\d.]+)-([\d.]+) (.+)',l): S[k].append((float(m[1]),float(m[2]),m[3].strip()))
    return S
def make(k,C):
    p=D+f'ssas/{k}.zip'
    E,eo=zko.read(open(p,'rb').read()); F={x[1]:zko.get(x) for x in E}; s=F[b'ssa']; A=ssad.load(s); v=0
    for w in A['parts']:
        if w[18]:
            for f,a in ssad.keys(s,w[18]):
                if s[a:a+6]==b'voice:': v=f
    T=[(max(1,round(v+a*30)),min(A['end'],round(v+b*30))) for a,b,_ in C]; assert all(a<b for a,b in T) and all(T[i][1]<=T[i+1][0] for i in range(len(T)-1)),(k,T)
    idx,pal,R=atlas([c[2] for c in C]); e=txd.ents(F[b'txd']); nm=re.sub(r'\d+$',lambda m:str(max(int(x[1].split('@')[-1]) for x in e)+1),e[-1][1]); t=addtxd(F[b'txd'],idx,pal,nm.encode()); s2=addssa(s,len(txd.ents(F[b'txd'])),R,T)
    os.makedirs(O+'ssas',exist_ok=True); open(O+f'ssas/{k}.zip','wb').write(zko.write(E,eo,{b'ssa':s2,b'txd':t})); return t,s2
if __name__=='__main__':
    S=spec()
    for k,C in S.items():
        if C: make(k,C)
    print('연출 자막',sum(1 for c in S.values() if c),'장면',sum(map(len,S.values())),'줄')
