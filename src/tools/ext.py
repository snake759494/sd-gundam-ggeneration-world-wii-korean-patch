"""번역 대상 추출 -> work/tr/src.json {분류: {원문: [위치들]}}"""
import sys,struct,re,glob,json,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import ssh
D='work/x/data/'; JP=re.compile('[ぁ-ヿ一-鿿々]')
def ptrstr(p):
    """포인터가 가리키는 문자열: [(포인터위치들, 시작, 문자열)]"""
    b,body,R=ssh.load(p); T={}
    for r in R: T.setdefault(struct.unpack_from('>I',body,r)[0],[]).append(r)
    o=[]
    for v,rs in sorted(T.items()):
        if v>=len(body) or v==0: continue
        e=body.find(b'\0',v)
        if e<=v: continue
        raw=body[v:e]
        try: s=raw.decode('cp932')
        except UnicodeDecodeError: continue
        if any(ord(c)<32 and c not in '\n\r\t' for c in s): continue
        o.append((rs,v,s))
    return body,R,o
def essb(p):
    """ESSB 문자열: [(문자열 구역 안 위치, 문자열, [06 명령 위치])]"""
    b,body,R=ssh.load(p); h=struct.unpack_from('>17I',b,16); so,sn=h[2],h[10]; S=body[so:so+sn]; code=body[h[1]:so]; r=[]; i=0
    while i<sn:
        e=S.index(b'\0',i); s=S[i:e].decode('cp932','replace')
        if JP.search(s) or '$' in s: r.append((i,s,[h[1]+m.start()+1 for m in re.finditer(re.escape(b'\x06'+struct.pack('>I',i)),code)]))
        i=e+1
    return r
if __name__=='__main__':
    out={}
    def add(c,s,w): out.setdefault(c,{}).setdefault(s,[]).append(w)
    for n in('database','profile'):
        for rs,v,s in ptrstr(D+f'foundation/{n}.dat')[2]:
            if JP.search(s): add(n,s,v)
    for p in sorted(glob.glob(D+'tmap/stage/*/stage.dat')):
        for rs,v,s in ptrstr(p)[2]:
            if JP.search(s): add('stage',s,p.split(os.sep)[-2][:3])
    for p in sorted(glob.glob(D+'tmap/stage/*/script.esm')):
        for i,s,H in essb(p):
            add('talk' if '$' in s else 'script_etc',s,p.split(os.sep)[-2][:3])
    for p in sorted(glob.glob(D+'layout/*.esm'))+[D+'foundation/system.esm']:
        for i,s,H in essb(p): add('layout',s,os.path.basename(p)[:-4])
    json.dump(out,open('work/tr/src.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
    tm=json.load(open('work/tr/tm3d.json',encoding='utf-8'))
    N=lambda s:re.sub(r'\$[a-z]\d*|\\n|[\s　]','',s)
    T={N(k):v for g in('text','g_names','code','stage') for k,v in tm[g].items()}
    for c,d in out.items():
        h=[s for s in d if N(s) in T]; print(c,len(d),sum(map(len,d)),'TM',len(h),sum(map(len,h)))
