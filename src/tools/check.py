"""번역 검사: check.py 이름… (n 이름류, t 이벤트 대사, b 전투 대사, p 도감, c 조건문, u 설명문)"""
import sys,re,glob
def load(n):
    o={}
    for p in sorted(glob.glob(f'work/tr/out/{n}.txt')+glob.glob(f'work/tr/out/{n}_*.txt')):
        for l in open(p,encoding='utf-8-sig'):
            l=l.rstrip('\r\n')
            if '\t' in l: i,t=l.split('\t',1); 
            else: continue
            if i.strip().isdigit(): o[int(i)]=t.strip('\t')
    return o
def src(n): return [(int(a[0]),a[1:-1],a[-1]) for a in (l.rstrip('\n').split('\t') for l in open(f'work/tr/in/{n}.txt',encoding='utf-8'))]
W=lambda s:sum(1 if ord(c)<128 else 2 for c in s)
LIM={'t':36,'b':36,'c':44,'u':36}
def chk(n):
    K=load(n); S=src(n); E=[]; k0=n[0]
    for i,inf,t in S:
        k=K.get(i); m=[]
        if not k: E.append((i,'누락',t)); continue
        if re.search('[ぁ-ゖァ-ヺ一-鿿]',k): m.append('가나/한자')
        if '%' in k or '\\' in k.replace('\\n',''): m.append('금지문자(% 또는 \\)')
        for c in set(k):
            try:
                if '가'<=c<='힣': c.encode('euc-kr')
                elif ord(c)>127: c.replace('·','・').replace('–','―').replace('—','―').replace('’',"'").replace('‘',"'").replace('“','"').replace('”','"').replace('～','〜').replace('〜','~').encode('cp932')
            except UnicodeEncodeError: m.append('쓸 수 없는 글자 '+c)
        if sorted(re.findall(r'\$i\d|#|\$\([^)]*\(|＠\d+|@\d+',t))!=sorted(re.findall(r'\$i\d|#|\$\([^)]*\(|＠\d+|@\d+',k)): m.append('코드($i, #, @ 등) 다름')
        if k0 in LIM:
            if t.count('|')!=k.count('|'): m.append(f'쪽 구분 | 개수 {t.count("|")}→{k.count("|")}')
            for a,b in zip(t.split('|'),k.split('|')):
                la,lb=a.split('\\n'),b.split('\\n'); mx=max(3 if k0 in'tbc' else 0,len(la))
                if len(lb)>mx: m.append(f'줄 수 {len(lb)}>{mx}')
                w=max(map(W,lb)); lim=max(LIM[k0],max(map(W,la))) if k0!='u' else max(18,max(map(W,la)))
                if w>lim: m.append(f'폭 {w}>{lim}')
        if k0=='n':
            lim=max(10,W(t)+(6 if W(t)>10 else 4))
            if W(k)>lim: m.append(f'폭 {W(k)}>{lim}')
            if t.count('\\n')!=k.count('\\n'): m.append('줄바꿈 수 다름')
        if m: E.append((i,', '.join(m),k))
    x=set(K)-{i for i,_,_ in S}
    print(n,'항목',len(S),'문제',len(E),('없는 번호 '+str(sorted(x)[:5]) if x else ''))
    for e in E[:60]: print(*e,sep=' | ')
    return len(E)
if __name__=='__main__': sys.exit(min(1,sum(chk(n) for n in sys.argv[1:])))
