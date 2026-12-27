"""빌드: work/patch/data/** (CPK 안 파일), work/patch_sys/main.dol, work/patch/opening.bnr 를 넣어 결과 ISO 생성.
python tools/py/gbuild.py 결과.iso   (있으면 달라진 2MB 구역만 갱신)
자리를 넘은 파일은 DATA00 앞쪽에 붙인 X 바이트 여유 공간에 둔다(CPK 시작 위치를 X 만큼 앞당김). DATA01 은 제자리 크기만 허용."""
import sys,os,struct,glob,json,hashlib,shutil,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import wbuild,inject,cpkls
from wbuild import Src,lock,G,GD
W=wbuild.W; X=0x4000000   # 64MB
def patch_utf(raw,edit):
    """@UTF 행 값 고치기: edit(행번호, {열:값}) -> {열:새 값} """
    b=bytearray(cpkls.deobf(raw)); t=8; ver,ro,so,do,nm,nc,rl,nr=struct.unpack_from('>HHIIIHHI',b,t); p=t+24; C=[]
    S=lambda o:bytes(b[t+so+o:b.index(b'\0',t+so+o)]).decode('utf-8','replace')
    for _ in range(nc):
        fl=b[p]; n=S(struct.unpack_from('>I',b,p+1)[0]); p+=5; z=fl&15; sz=8 if z==0xB else 4 if z==0xA else struct.calcsize('>'+cpkls.SZ[z])
        cp=None
        if fl&0x20: cp=p; p+=sz
        C.append((n,fl,z,sz,cp))
    for r in range(nr):
        q=t+ro+r*rl; v={}; at={}
        for n,fl,z,sz,cp in C:
            if fl&0x40: a=q; q+=sz
            else: a=cp
            if a is None: continue
            at[n]=(a,z); v[n]=S(struct.unpack_from('>I',b,a)[0]) if z==0xA else None if z==0xB else struct.unpack_from('>'+cpkls.SZ[z],b,a)[0]
        for n,x in (edit(r,v) or {}).items(): a,z=at[n]; struct.pack_into('>'+cpkls.SZ[z],b,a,x)
    return bytes(b) if raw[:4]==b'@UTF' else cpkls.deobf2(bytes(b))
def main(out):
    S=Src(W+'/original.iso'); boot=S.read(0,0x440); fo,fs=[struct.unpack('>I',boot[a:a+4])[0]<<2 for a in(0x424,0x428)]
    fst=bytearray(S.read(fo,fs)); paths=inject.fst_entries(fst); w=[]; T=json.load(open(W+'/fst.json',encoding='utf-8')); P=W+'/patch/'
    new={os.path.relpath(p,P).replace(os.sep,'/'):p for p in glob.glob(P+'data/**/*',recursive=True) if os.path.isfile(p)}; used=set()
    for c in('DATA00','DATA01'):
        L=json.load(open(f'{W}/cpk_{c}.json',encoding='utf-8')); base,size=T[f'cpk/{c}.cpk']; mine=[r for r in L if r[0] in new]
        if not mine and c=='DATA01': continue
        off=sorted({r[1] for r in L}); nxt=dict(zip(off,off[1:]+[size])); shift=X if c=='DATA00' else 0; nb=base-shift; free=2131968; E={}; grow=0
        for p,a,z,_,i in mine:
            d=open(new[p],'rb').read(); used.add(p)
            if len(d)<=nxt[a]-a: w.append((base+a,d)); E[p]=(a+shift,len(d))
            else:
                assert shift,('DATA01 파일이 커짐',p,len(d),nxt[a]-a); w.append((nb+free,d)); E[p]=(free,len(d)); free+=-(-len(d)//2048)*2048; grow+=1; assert free<X+2131968-2048
        H=S.read(base,2048+1799216+0 if c=='DATA00' else 2048+390432); n=struct.unpack_from('<Q',H,8)[0]
        def eh(r,v):
            e={k:v[k]+shift for k in('EtocOffset',) if v.get(k)}; 
            if shift: e['ContentSize']=v['ContentSize']+shift
            return e
        h=H[:16]+patch_utf(H[16:16+n],eh)+H[16+n:2048]; tn=struct.unpack_from('<Q',H,2056)[0]
        def et(r,v):
            p=(v['DirName']+'/' if v.get('DirName') else '')+v['FileName']; e={}
            if p in E: e={'FileOffset':E[p][0]-2048,'FileSize':E[p][1],'ExtractSize':E[p][1]}
            elif shift: e={'FileOffset':v['FileOffset']+shift}
            return e
        w+=[(nb,h),(nb+2048,H[2048:2064]+patch_utf(H[2064:2064+tn],et)+H[2064+tn:])]
        if shift: w.append((nb+1802240,S.read(base+1802240,2131968-1802240)))
        i=paths[f'cpk/{c}.cpk']; fst[i*12+4:i*12+12]=struct.pack('>II',nb>>2,size+shift); print(c,'바뀐 파일',len(mine),'자리 옮김',grow,free-2131968)
    miss=set(new)-used
    assert not miss,('CPK에 없는 파일',list(miss)[:5])
    dol=struct.unpack('>I',boot[0x420:0x424])[0]<<2; dp=W+'/patch_sys/main.dol'
    if os.path.exists(dp):
        d=open(dp,'rb').read(); assert len(d)==os.path.getsize(W+'/orig/main.dol'); w.append((dol,d))
    bp=P+'opening.bnr'
    if os.path.exists(bp): d=open(bp,'rb').read(); assert len(d)==T['opening.bnr'][1]; w.append((T['opening.bnr'][0],d))
    w.append((fo,bytes(fst))); Q=collections.defaultdict(list)
    for o,d in w:
        p=0
        while p<len(d): g=(o+p)//GD; k=min(len(d)-p,GD-(o+p)%GD); Q[g].append(((o+p)%GD,d,p,k)); p+=k
    if not os.path.exists(out): print('원본 복사 중',flush=True); shutil.copyfile(W+'/original.iso',out+'.tmp'); os.replace(out+'.tmp',out)
    sf=W+'/'+os.path.basename(out)+'.state'; st=json.load(open(sf)) if os.path.exists(sf) else {}; S.f.seek(S.h3); h3=bytearray(S.f.read(0x18000)); n=0
    with open(out,'r+b') as f:
        for g in sorted(set(Q)|{int(x) for x in st}):
            if g not in Q: f.seek(S.base+g*G); f.write(S.raw(g)); st.pop(str(g)); n+=1; continue
            pl=bytearray(S.grp(g))
            for a,d,p,k in Q[g]: pl[a:a+k]=d[p:p+k]
            m=hashlib.md5(pl).hexdigest(); old=st.get(str(g))
            if old and old[0]==m: h3[g*20:g*20+20]=bytes.fromhex(old[1]); continue
            b,h=lock(S.A,pl); f.seek(S.base+g*G); f.write(b); h3[g*20:g*20+20]=h; st[str(g)]=[m,h.hex()]; n+=1
        f.seek(S.h3); f.write(h3); S.f.seek(S.tmd); f.seek(S.tmd); f.write(S.f.read(S.tmds))
    json.dump(st,open(sf,'w')); inject.fix_tmd(out); print('고친 구역',n,'/ 바뀐 구역',len(st))
if __name__=='__main__': main(os.path.abspath(sys.argv[1]))
