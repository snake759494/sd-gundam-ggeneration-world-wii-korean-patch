"""CPK 목차 읽기: work/cpk_<이름>.json = [[경로, 절대오프셋(CPK 안), 압축크기, 원크기, id]]"""
import sys,os,struct,json,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import wbuild; W=wbuild.W
def deobf(b):
    if b[:4]==b'@UTF': return b
    m=0x655F; o=bytearray(len(b))
    for i,c in enumerate(b): o[i]=c^(m&255); m=m*0x4115&0xffffffff
    return bytes(o)
SZ={0:'B',1:'b',2:'H',3:'h',4:'I',5:'i',6:'Q',7:'q',8:'f',9:'d'}
def utf(b):
    b=deobf(b); assert b[:4]==b'@UTF'; t=b[8:]
    ver,ro,so,do,nm,nc,rl,nr=struct.unpack_from('>HHIIIHHI',t,0)
    S=lambda o:t[so+o:t.index(b'\0',so+o)].decode('utf-8','replace')
    def rd(k,p):
        if k==0xA: return S(struct.unpack_from('>I',t,p)[0]),p+4
        if k==0xB: o,n=struct.unpack_from('>II',t,p); return t[do+o:do+o+n],p+8
        f='>'+SZ[k]; return struct.unpack_from(f,t,p)[0],p+struct.calcsize(f)
    p=24; C=[]
    for _ in range(nc):
        fl=t[p]; p+=1; n=None
        if fl&0x10: n=S(struct.unpack_from('>I',t,p)[0]); p+=4
        v=None
        if fl&0x20: v,p=rd(fl&15,p)
        C.append((n,fl,v))
    R=[]
    for r in range(nr):
        p=ro+r*rl; d={}
        for n,fl,v in C:
            if fl&0x40: v,p=rd(fl&15,p)
            d[n]=v
        R.append(d)
    return R
if __name__=='__main__':
    S=wbuild.Src(W+'/original.iso'); T=json.load(open(W+'/fst.json',encoding='utf-8'))
    for n,(o,s) in T.items():
        if not n.endswith('.cpk'): continue
        rd=lambda a,k:S.read(o+a,k)
        def chunk(a): h=rd(a,16); k=struct.unpack_from('<Q',h,8)[0]; return h[:4],rd(a+16,k)
        m,b=chunk(0); H=utf(b)[0]; print(n,m,s,{k:v for k,v in H.items() if v not in(None,0,'')})
        L=[]; co=H.get('ContentOffset') or 0; to=H.get('TocOffset')
        if to:
            m,b=chunk(to); print(m,len(b))
            for r in utf(b): L.append([(r['DirName']+'/' if r['DirName'] else '')+r['FileName'],min(to,co)+r['FileOffset'],r['FileSize'],r['ExtractSize'],r.get('ID')])
        json.dump(L,open(W+'/cpk_'+os.path.basename(n)[:-4]+'.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
        D=collections.defaultdict(lambda:[0,0,0])
        for p,a,z,x,i in L: k='/'.join(p.split('/')[:-1])+'/*'+os.path.splitext(p)[1]; D[k][0]+=1;D[k][1]+=z;D[k][2]+=x
        print(len(L)); 
        for k,v in sorted(D.items()): print(f'{v[0]:6d} {v[1]/1048576:9.2f} {v[2]/1048576:9.2f}MB {k}')
