"""그림 한글화 적용: 규격(work/tr/img/*.txt)대로 그려 work/patch/data/** 에 저장. 같은 그림(픽셀이 같은 것)은 게임 전체에서 찾아 모두 바꾼다
 map  : 게임 안 모든 그림을 훑어 같은 그림 위치표 work/imgmap.json 을 만듦(규격의 대상 그림이 늘었을 때만)
 build: 위치표대로 넣음"""
import sys,os,re,json,glob,hashlib,pickle; sys.path.insert(0,'tools/py'); import imgko,txd,zko,wbuild
from boxes import load
from multiprocessing import Pool
D='work/x/data/'; O='work/patch/data/'
def key(b,t):
    n=(t[11] if len(t)>11 and t[11]>t[10] else t[10]+(-(-t[2]//8)*8)*(-(-t[3]//4)*4)*(4 if t[7]==3 else 1))
    h=hashlib.md5(b[t[10]:n]); P=txd.pal(b,t) if t[7]!=3 else b''; h.update(P.tobytes() if hasattr(P,'tobytes') else bytes(P)); return f'{t[2]}x{t[3]}x{t[7]}:'+h.hexdigest()
def scan(a):
    name,d,want=a; r=[]
    try: E=txd.ents(d)
    except Exception: return r
    for t in E:
        if (t[2],t[3],t[7]) in want:
            try: r.append((key(d,t),name,t[0]))
            except Exception: pass
    return r
def mkmap():
    S=imgko.specs(); K={}; W=set()
    for n in S:
        r,i=n.split('#'); p,b=load(r); t=txd.ents(b)[int(i)]; K.setdefault(key(b,t),n); W.add((t[2],t[3],t[7]))
    M={n:[] for n in K.values()}
    def it():
        for p in glob.glob(D+'**/*.txd',recursive=True): yield p.replace('\\','/')[len(D):],open(p,'rb').read(),W
        for q in('work/z.pkl','work/z2.pkl'):
            Z,_=pickle.load(open(q,'rb'))
            for f,ps,d in Z.values():
                if d is not None: yield '|'.join((x[5:] if x.startswith('data/') else x)+':'+f for x in ps),d,W
    with Pool(6) as P:
        for r in P.imap_unordered(scan,it(),chunksize=8):
            for k,name,i in r:
                if k in K:
                    for x in name.split('|'): M[K[k]].append([x,i])
    for n in S: M.setdefault(n,[])
    json.dump(M,open('work/imgmap.json','w',encoding='utf8'),ensure_ascii=False,indent=0); print('대상',len(S),'위치',sum(map(len,M.values())),'없는 것',[n for n,v in M.items() if not v][:9])
def one(a):
    n,L=a; r,i=n.split('#'); p,b=load(r); b=bytearray(b); t=txd.ents(bytes(b))[int(i)]; q=txd.decode(bytes(b),t).copy(); o=q.copy()
    for bx,tx,op in L: imgko.draw(q,bx,tx,op)
    e=imgko.encode(b,t,o,q); g=min(512,abs(t[9]-t[8])); w=-(-t[2]//(8 if t[7]!=3 else 4))*(8 if t[7]!=3 else 4)*(-(-t[3]//4)*4)*(4 if t[7]==3 else 1); return n,(bytes(b[t[10]:t[10]+w]),bytes(b[t[8]:t[8]+g]) if t[7]&15==4 else b'',bytes(b[t[9]:t[9]+g]) if t[7]&15==4 else b''),e
def build():
    S=imgko.specs(); M=json.load(open('work/imgmap.json',encoding='utf8')); lost=[n for n in S if n not in M]; assert not lost,('map 을 다시 만들 것',lost[:3])
    with Pool(6) as P: R=dict((n,(d,e)) for n,d,e in P.imap_unordered(one,list(S.items()),chunksize=8))
    F={}
    for n,v in M.items():
        if n in R:
            for x,i in v: F.setdefault(x,[]).append((i,R[n][0]))
    ex=json.load(open('work/tr/img_extra.json',encoding='utf8')) if os.path.exists('work/tr/img_extra.json') else {}
    def put(d,L):
        d=bytearray(d)
        for i,q in L:
            t=txd.ents(bytes(d))[i]
            for k,o in zip(q,(t[10],t[8],t[9])): d[o:o+len(k)]=k
        return bytes(d)
    Z={}; n1=0
    for x,L in F.items():
        if ':' in x: z,m=x.split(':',1); Z.setdefault(z,{})[m]=L; continue
        os.makedirs(os.path.dirname(O+x),exist_ok=True); open(O+x,'wb').write(put(open(D+x,'rb').read(),L)); n1+=1
    s=wbuild.Src('work/original.iso'); base=json.load(open('work/fst.json',encoding='utf8')); C={}
    for c in('DATA00','DATA01'):
        for e in json.load(open(f'work/cpk_{c}.json',encoding='utf8')): C[e[0][5:] if e[0].startswith('data/') else e[0]]=(base[f'cpk/{c}.cpk'][0]+e[1],e[2])
    for z in sorted(Z,key=lambda k:C[k][0]):
        p=O+z
        b=open(p,'rb').read() if z.startswith('layout/') and os.path.exists(p) else s.read(*C[z]); E,eo=zko.read(b); new={}
        for x in E:
            m=x[1].decode('cp932')
            if m in Z[z]: new[x[1]]=put(zko.get(x),Z[z][m])
        assert len(new)==len(Z[z]),(z,Z[z].keys()); os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'wb').write(zko.write(E,eo,new))
    # 게임에 들어 있는 공식 한국어판: 스트랩 안내, 홈 버튼 메뉴 / 배너 이름
    import csv,io,struct
    def rez(z,f): E,eo=zko.read(s.read(*C[z])); d={x[1].decode('cp932'):zko.get(x) for x in E}; os.makedirs(O+'wii',exist_ok=True); open(O+z,'wb').write(zko.write(E,eo,{k.encode():v for k,v in f(d).items()}))
    rez('wii/strapinfo.zip',lambda d:{'JP_Japanese.txd':d['KR_Korean.txd']})
    def home(d):
        r={'homeBtn.arc':d['homeBtn_KOR.arc'],'LZ77_homeBtn.arc':d['LZ77_homeBtn_KOR.arc']}
        for n in('home.csv','home_nosave.csv'):
            t=d[n].decode('utf-16'); L=[]
            for w in re.findall(r'(?:[^\t\r\n"]|"[^"]*")(?:[^\r\n"]|"[^"]*")*(?:\r?\n)?',t):
                q=re.findall(r'"[^"]*"',w); L.append(w.replace(q[0],q[-1],1) if len(q)>=10 else w)
            assert sum(map(len,re.findall(r'"[^"]*"',t))); r[n]=b'\xfe\xff'+''.join(L).encode('utf-16-be')
        return r
    rez('wii/hbm.zip',home)
    b=bytearray(s.read(*base['opening.bnr'])); i=b.find(b'IMET')-0x40; nm='SD건담 G제네레이션 월드'
    for j in(0,9): b[i+0x5c+84*j:i+0x5c+84*j+84]=nm.encode('utf-16-be').ljust(84,b'\0')
    b[i+0x5f0:i+0x600]=bytes(16); b[i+0x5f0:i+0x600]=hashlib.md5(b[i:i+0x600]).digest(); open('work/patch/opening.bnr','wb').write(b)
    print('그림',len(R),'파일',n1,'zip',len(Z),'색 오차 큰 것',sorted(((round(e,1),n) for n,(d,e) in R.items()),reverse=True)[:5])
if __name__=='__main__': mkmap() if sys.argv[1:]==['map'] else build()
