"""번역 넣기: work/tr/ko/*.json({원문:번역}) -> work/patch/data/**. 글꼴도 함께 만든다"""
import sys,os,json,glob,re,struct; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import ssh,ext,afd,fontko,zko
D='work/x/data/'; O='work/patch/data/'; FULL={'·':'・','—':'―','–':'―','’':"'",'‘':"'",'“':'"','”':'"','～':'〜'}
MAP={}
ARR=json.load(open('work/tr/arr.json',encoding='utf-8'))
def tr(s):
    t=MAP.get(s)
    if t is None and '\r\n' in s:
        t=MAP.get(s.replace('\r\n','\n')); t=t and t.replace('\n','\r\n')
    return t
def load():
    for p in sorted(glob.glob('work/tr/ko/*.json')): MAP.update(json.load(open(p,encoding='utf-8')))
    for k,v in MAP.items():
        if '［' in k: MAP[k]=v.replace('[','［').replace(']','］')   # 게임은 전각 ［ 부터 뒤를 화면에서 숨긴다(내부 꼬리표)
    return MAP
CH={}; POOL=fontko.pool()
def code(c):
    if c not in CH: CH[c]=POOL[len(CH)]
    return CH[c]
def norm(s):
    s=''.join(FULL.get(c,c) for c in s)
    # 제어 코드 바로 뒤의 숫자는 코드로 읽히므로 전각으로. 같은 줄의 다른 숫자도 모양을 맞춘다
    F=lambda t:''.join(chr(ord(c)+0xfee0) if '0'<=c<='9' else c for c in t); C=r'(\$s(?:100|[2-9]0)|\$i\d|\$[ne])'; r=[]; full=False
    P=re.split(C,s)
    L=[[]]
    for x in P:
        L[-1].append(x)
        if x=='$n': L.append([])
    pre=''
    for l in L:
        full=False; q=pre
        for x in l:
            if re.fullmatch(C,x): q=x
            elif x: full|=bool(q) and x[0].isdigit() and x[0].isascii(); q=''
        r+=[x if re.fullmatch(C,x) or not full else F(x) for x in l]; pre=l[-1] if l and l[-1]=='$n' else ''
    return ''.join(r)
def enc(s):
    o=bytearray()
    for c in norm(s):
        if '가'<=c<='힣': o+=code(c).to_bytes(2,'big')
        else: o+=('\u301c' if c=='〜' else c).encode('cp932') if c!='〜' else b'\x81\x60'
    return bytes(o)
def ptr_file(rel,f=None):
    """f(원문, 포인터위치들)->번역 또는 None"""
    p=D+rel; b,body,R=ssh.load(p); _,_,L=ext.ptrstr(p); body=bytearray(body); tail=bytearray(); base=len(body); pool={}; n=0
    starts=sorted(v for _,v,_ in L); S0=set(starts)
    allp=sorted({struct.unpack_from('>I',body,r)[0] for r in R})
    for rs,v,s in L:
        t=f(s,rs) if f else MAP.get(s)
        if t is None or t==s: continue
        old=len(s.encode('cp932')); e=enc(t); n+=1
        inner=[q for q in allp if v<q<=v+old] if old<400 else []
        if len(e)<=old and not inner: body[v:v+old]=e+bytes(old-len(e))
        else:
            if e not in pool: pool[e]=base+len(tail); tail+=e+b'\0'
            for r in rs: struct.pack_into('>I',body,r,pool[e])
    tail+=b'\0'*(-(base+len(tail))%4) if tail else b''
    r=struct.unpack_from('>I',b,8)[0]; out=bytes(body)+bytes(tail)
    if r!=0xffffffff: out=out[:8]+struct.pack('>I',len(out))+out[12:]+b[r:]
    if n: os.makedirs(os.path.dirname(O+rel),exist_ok=True); open(O+rel,'wb').write(out)
    return n,len(out)-len(b)
def essb(rel,f=None,ref=False,p=None,ret=False,key=False):
    """ref: 화면 코드가 가리키는 문자열만 / ret: 저장하지 않고 (개수,자료)를 돌려줌"""
    p=p or D+rel; b,body,R=ssh.load(p); L=ext.essb(p); h=struct.unpack_from('>17I',b,16); so,sn=h[2],h[10]; body=bytearray(body); tail=bytearray(); n=0
    for i,s,H in L:
        t=f(s) if f else tr(s) or (ref and ARR['arr'].get(s)) or None
        if ref and not H:
            t=(key and ARR['key'].get(s)) or ARR['arr'].get(s)   # 배열 표로만 참조: 길이가 같거나 짧을 때만 제자리로
            if t: assert len(enc(t))<=len(s.encode('cp932')),(s,t)
        if t is None or t==s: continue
        old=len(s.encode('cp932','replace')); e=enc(t); n+=1
        if len(e)<=old: body[so+i:so+i+old]=e+bytes(old-len(e))
        else:
            assert H,(rel,s,t); q=sn+len(tail); tail+=e+b'\0'
            for x in H: struct.pack_into('>I',body,x,q)
    end=h[3]; new=so+sn+len(tail); d=-(-new//4)*4-end if tail else 0; d=max(d,0)
    if tail:
        body=body[:so+sn]+tail+bytes(end+d-new)+body[end:]; m=lambda v:v+d if v>=end else v
        R2=[m(r) for r in R]
        for r in R2: struct.pack_into('>I',body,r,m(struct.unpack_from('>I',body,r)[0]))
        struct.pack_into('>I',body,16+4*10,sn+len(tail)); R=R2
    out=bytes(body); out=out[:8]+struct.pack('>I',len(out))+out[12:]+b'SSHF'+struct.pack('>%dI'%(len(R)+1),len(R),*R)
    if ret: return n,out
    if n: os.makedirs(os.path.dirname(O+rel),exist_ok=True); open(O+rel,'wb').write(out)
    return n,len(out)-len(b)
def main():
    if os.path.exists('work/tr/hmap.json'): CH.update(json.load(open('work/tr/hmap.json',encoding='utf-8')))   # 배정 고정: 옛 세이브 제목이 깨지지 않게
    load(); T=[]; COND=json.load(open('work/tr/ko/cond.json',encoding='utf-8'))   # 승리·패배·브레이크 조건: $ 없이 화면에 나오는 글
    for n in('database','profile'): T.append((n,ptr_file(f'foundation/{n}.dat')))
    for p in sorted(glob.glob(D+'tmap/stage/*')):
        k=os.path.basename(p)
        for x,g in(('script.esm',lambda r:essb(r,lambda s:MAP.get(s) if '$' in s or s in COND else None)),('stage.dat',ptr_file)): T.append((k+x,g(f'tmap/stage/{k}/{x}')))
    for p in sorted(glob.glob(D+'layout/*.esm')): T.append((os.path.basename(p),essb('layout/'+os.path.basename(p),ref=True,key=os.path.basename(p) in('nameentry.esm','option.esm'))))
    T.append(('system',essb('foundation/system.esm',ref=True)))
    for i in range(3): T.append((f'credit{i}',essb(f'foundation/credit/credit{i}.esm',lambda s:'\\n'.join(MAP.get(l,l) for l in s.split('\\n')) if len(s)>999 else None)))
    global ZN; ZN=0
    for p in sorted(glob.glob(D+'layout/*.zip')):
        R,e=zko.read(open(p,'rb').read()); k=os.path.basename(p); new={}
        for x in R:
            if not x[1].lower().endswith(b'.esm'): continue
            q='work/tmp.esm'; open(q,'wb').write(zko.get(x)); n,o=essb('',ref=True,p=q,ret=True); os.remove(q)
            if n: new[x[1]]=o; ZN+=n
        for x in glob.glob(f'work/pz/layout/{k}/*'): new[os.path.basename(x).encode()]=open(x,'rb').read()
        if new: os.makedirs(O+'layout',exist_ok=True); open(O+'layout/'+k,'wb').write(zko.write(R,e,new))
    import dolko; print('zip 안 문자열',ZN,'실행파일',dolko.apply(enc))
    print('바뀐 문자열',sum(a for _,(a,_) in T),'커진 파일',[(k,d) for k,(a,d) in T if d>0][:12])
    b=open(D+'foundation/font.afd','rb').read(); os.makedirs(O+'foundation',exist_ok=True); r=afd.build(b,{c:fontko.glyph(h) for h,c in CH.items()}); open(O+'foundation/font.afd','wb').write(r); print('글자',len(CH),'글꼴',len(b),'->',len(r))
    json.dump(CH,open('work/tr/hmap.json','w',encoding='utf-8'),ensure_ascii=False)
if __name__=='__main__': main()
