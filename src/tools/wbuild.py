"""원본 ISO에서 바뀐 2MB 구역만 풀어 고치고 다시 잠가 결과 ISO에 쓴다.
python tools/py/wbuild.py 결과.iso   (없으면 원본을 복사해 만든다. 있으면 달라진 구역만 갱신/원복)
넣는 것: work/patch/files/** (통째 파일), work/patch/rsp.pkl {(파일, 위치): 바이트} (제자리 조각), work/patch_sys/main.dol"""
import sys,os,struct,hashlib,ctypes,glob,json,re,subprocess,pickle,shutil,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import inject
W=inject.W; CL,HD,DS=0x8000,0x400,0x7C00; G=64*CL; GD=64*DS; sha=lambda b:hashlib.sha1(b).digest()
bc=ctypes.WinDLL('bcrypt')
class AES:
    def __init__(s,key):
        s.a=ctypes.c_void_p(); bc.BCryptOpenAlgorithmProvider(ctypes.byref(s.a),'AES',None,0); m='ChainingModeCBC'.encode('utf-16le')+b'\0\0'
        bc.BCryptSetProperty(s.a,'ChainingMode',m,len(m),0); s.k=ctypes.c_void_p(); assert bc.BCryptGenerateSymmetricKey(s.a,ctypes.byref(s.k),None,0,key,16,0)==0
    def run(s,f,d,iv):
        o=ctypes.create_string_buffer(len(d)); v=ctypes.create_string_buffer(bytes(iv),16); n=ctypes.c_ulong()
        r=f(s.k,bytes(d),len(d),None,v,16,o,len(d),ctypes.byref(n),0); assert r==0,hex(r&0xffffffff); return o.raw
    def dec(s,d,iv): return s.run(bc.BCryptDecrypt,d,iv)
    def enc(s,d,iv): return s.run(bc.BCryptEncrypt,d,iv)
def unlock(A,blob):
    out=bytearray()
    for c in range(len(blob)//CL): b=blob[c*CL:(c+1)*CL]; out+=A.dec(b[HD:],b[0x3D0:0x3E0])
    return out
def lock(A,plain):
    k=len(plain)//DS; h0=[b''.join(sha(plain[c*DS+q*0x400:c*DS+(q+1)*0x400]) for q in range(31)) if c<k else None for c in range(64)]
    h1=[b''.join(sha(h0[s*8+q]) if h0[s*8+q] else bytes(20) for q in range(8)) for s in range(8)]; h2=b''.join(sha(x) if h0[s*8] else bytes(20) for s,x in enumerate(h1)); o=bytearray()
    for c in range(k):
        h=A.enc(h0[c]+bytes(20)+h1[c//8]+bytes(32)+h2+bytes(32),bytes(16)); o+=h+A.enc(plain[c*DS:(c+1)*DS],h[0x3D0:0x3E0])
    return bytes(o),sha(h2)
def title_key(iso):
    t=subprocess.run([W+'/../tools/wit/wit.exe','dump','-lll',os.path.basename(iso)],cwd=os.path.dirname(iso),capture_output=True,text=True,encoding='utf-8',errors='replace').stdout
    p=t.split('type 0 [DATA]')[1]; return bytes.fromhex(re.search(r'Partition key:\s+([0-9a-f ]{35})',p).group(1).replace(' ',''))
class Src:
    """원본의 데이터 파티션(평문) 읽기"""
    def __init__(s,iso):
        s.f=open(iso,'rb'); s.po=inject.data_partition(s.f); s.f.seek(s.po+0x2B8); d,n=struct.unpack('>II',s.f.read(8)); s.base=s.po+(d<<2); s.ncl=(n<<2)//CL; s.size=s.ncl*DS; s.A=AES(title_key(iso)); s.c=collections.OrderedDict()
        s.tmd,s.tmds,s.h3=inject.part_meta(s.f,s.po)
    def raw(s,g): s.f.seek(s.base+g*G); return s.f.read(min(64,s.ncl-g*64)*CL)
    def grp(s,g):
        if g not in s.c:
            s.c[g]=unlock(s.A,s.raw(g)); 
            if len(s.c)>40: s.c.popitem(last=False)
        return s.c[g]
    def read(s,o,n):
        r=bytearray()
        while n>0: g=o//GD; k=min(n,GD-o%GD); r+=s.grp(g)[o%GD:o%GD+k]; o+=k; n-=k
        return bytes(r)
def w0(w): return [(o,len(d)) for o,d in w]
def main(out):
    S=Src(W+'/original.iso'); boot=S.read(0,0x440); dol=struct.unpack('>I',boot[0x420:0x424])[0]<<2; fo,fs=[struct.unpack('>I',boot[a:a+4])[0]<<2 for a in (0x424,0x428)]
    fst=bytearray(S.read(fo,fs)); paths=inject.fst_entries(fst); w=[]; grow=[]; ent=lambda i:struct.unpack('>II',fst[i*12+4:i*12+12]); P=W+'/patch/files'
    for fn in sorted(glob.glob(P+'/**/*',recursive=True)):
        if not os.path.isfile(fn): continue
        rel=os.path.relpath(fn,P).replace(os.sep,'/'); i=paths[rel]; o,s=ent(i); d=open(fn,'rb').read()
        if len(d)>s: grow.append((rel,d))
        else: w.append((o<<2,d)); fst[i*12+4:i*12+12]=struct.pack('>II',o,len(d))
    for rp in glob.glob(W+'/patch/pieces*.pkl'):
        for (rel,off),d in pickle.load(open(rp,'rb')).items(): o,s=ent(paths[rel]); assert off+len(d)<=s; w.append(((o<<2)+off,d))
    class PR:
        size=S.size; read=staticmethod(S.read)
    from collections import Counter
    dp=W+'/patch_sys/main.dol'; gone=Counter((ent(paths[r])[0]<<2,ent(paths[r])[1]) for r,_ in grow); U=Counter(inject.used_ranges(PR)); U.subtract({k:1 for k in gone})   # 옮길 파일의 옛 자리도 빈 자리
    assert not any(any(a[0]<o+s and o<a[0]+a[1] for a in gone) for o,s in w0(w)), '겹침'
    gaps=[];e=0
    for o,s in sorted(k for k,v in U.items() if v>0)+[((S.ncl-1)//64*GD,0)]:
        if o>e: gaps.append([e,o])
        e=max(e,o+s)
    def alloc(n):
        al=0x7ff if n>=0x8000 else 0x1f
        for g in sorted(gaps,key=lambda g:g[1]-g[0]):
            st=(g[0]+al)&~al
            if st+n<=g[1]: gaps.append([st+n,g[1]]); g[1]=st; return st
        raise SystemExit('빈 공간 부족: %d'%n)
    grow.sort(key=lambda x:-len(x[1]))
    print('빈 공간',sum(b-a for a,b in gaps)>>20,'MB')
    for rel,d in grow: o=alloc(len(d)); w.append((o,d)); i=paths[rel]; fst[i*12+4:i*12+12]=struct.pack('>II',o>>2,len(d))
    print('옮긴 파일',len(grow),sum(len(d) for _,d in grow)>>20,'MB / 남은 최대 자리',max(b-a for a,b in gaps)>>10,'KB')
    if os.path.exists(dp):
        d=open(dp,'rb').read()
        if len(d)>inject.dol_len(PR,dol): o=alloc(len(d)); w.append((0x420,struct.pack('>I',o>>2))); dol=o
        w.append((dol,d))
    w.append((fo,bytes(fst))); T=collections.defaultdict(list)
    for o,d in w:
        p=0
        while p<len(d): g=(o+p)//GD; k=min(len(d)-p,GD-(o+p)%GD); T[g].append(((o+p)%GD,d,p,k)); p+=k
    if not os.path.exists(out): print('원본 복사 중'); shutil.copyfile(W+'/original.iso',out+'.tmp'); os.replace(out+'.tmp',out); 
    sf=out+'.state'; st=json.load(open(sf)) if os.path.exists(sf) else {}; S.f.seek(S.h3); h3=bytearray(S.f.read(0x18000)); n=0
    with open(out,'r+b') as f:
        for g in sorted(set(T)|{int(x) for x in st}):
            if g not in T: f.seek(S.base+g*G); f.write(S.raw(g)); del st[str(g)]; n+=1; continue
            pl=bytearray(S.grp(g))
            for a,d,p,k in T[g]: pl[a:a+k]=d[p:p+k]
            m=hashlib.md5(pl).hexdigest(); old=st.get(str(g))
            if old and old[0]==m: h3[g*20:g*20+20]=bytes.fromhex(old[1]); continue
            if pl==S.grp(g) and not old: continue
            b,h=lock(S.A,pl); f.seek(S.base+g*G); f.write(b); h3[g*20:g*20+20]=h; st[str(g)]=[m,h.hex()]; n+=1
        f.seek(S.h3); f.write(h3); S.f.seek(S.tmd); f.seek(S.tmd); f.write(S.f.read(S.tmds))
    json.dump(st,open(sf,'w')); inject.fix_tmd(out); print('고친 구역',n,'/ 바뀐 구역',len(st))
if __name__=='__main__': main(os.path.abspath(sys.argv[1]))
