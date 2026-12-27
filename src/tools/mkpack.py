"""본문 번역 입력 묶음 -> work/tr/in/*.txt, 용어 *.gl, 번호표 body.json"""
import sys,re,glob,json,difflib,os; sys.path.insert(0,'tools/py'); import packt
from collections import Counter
d=json.load(open('work/tr/src.json',encoding='utf8')); N=json.load(open('work/tr/ko/names.json',encoding='utf8'))
G=[l.rstrip('\n').split('=',1) for l in open('work/tr/gloss2.txt',encoding='utf8') if '=' in l]; G=[g for g in G if len(g[0])>=2]
IDX={}; 
def put(n,rows):
    """rows: [(정보칸…, 표시문, 원문)]"""
    i0=len(IDX); tx=[]
    with open(f'work/tr/in/{n}.txt','w',encoding='utf8',newline='\n') as f:
        for r in rows:
            i=len(IDX); IDX[i]=(n,r[-1]); f.write('\t'.join([str(i)]+[x.replace('\t',' ') for x in r[:-1]])+'\n'); tx.append(r[-1].replace('\n','').replace('$n',''))
    t='\n'.join(tx); g=[a+'='+b for a,b in G if a in t]; open(f'work/tr/in/{n}.gl','w',encoding='utf8').write('\n'.join(g))
    print(n,len(rows),'원문',sum(map(len,tx)),'용어',len(g))
# 이벤트 대사
seen=set(); T=[]; C=[]
for p in sorted(glob.glob('work/x/data/tmap/stage/*/script.esm')):
    st=p.replace('\\','/').split('/')[-2][:3]
    for w,s in packt.speakers(p).values():
        if '$' not in s or s in seen: continue
        seen.add(s)
        if '$s' in s: T.append((f'{st} {w}',packt.simp(s),s))
        else: C.append((packt.simp(s),s))
print('화자 모름',Counter(r[0][4:]=='?' for r in T))
def split(R,k):
    tot=sum(len(r[-1]) for r in R); o=[[] for _ in range(k)]; a=0
    for r in R: o[min(k-1,a*k//tot)].append(r); a+=len(r[-1])
    return o
for i,x in enumerate(split(T,4)): put(f't{i}',x)
put('c0',C)
B=[(packt.simp(s,'\n'),s) for s in d['database'] if '$s' in s]
for i,x in enumerate(split(B,2)): put(f'b{i}',x)
put('u0',[(s.replace('\n','\\n'),s) for s in d['database'] if '$s' not in s and s not in N])
# 도감: 강제 줄바꿈 풀기
W=lambda s:sum(1 if ord(c)<128 else 2 for c in s)
def flow(s):
    L=s.split('\n'); o=[L[0]]
    for a,b in zip(L,L[1:]):
        if a and b and W(a)>=37 and not re.match('[■●◆○・※【★]',b): o[-1]+=b
        else: o.append(b)
    return '\\n'.join(o)
tm=json.load(open('work/tr/tm3d.json',encoding='utf8'))['text']; q=lambda s:re.sub(r'\\n|[\s　]','',s)
L=[(q(k),v) for k,v in tm.items() if len(k)>60]; S=[set(a[i:i+4] for i in range(len(a)-3)) for a,_ in L]
P=[]; nr=0
for s in d['profile']:
    if s in N: continue
    a=q(s); z=set(a[i:i+4] for i in range(len(a)-3)); best=max(range(len(L)),key=lambda i:len(z&S[i])/(len(z|S[i]) or 1)); r=''
    if len(z&S[best])/(len(z|S[best]) or 1)>.45: r=re.sub(r' *\\n *',' ',L[best][1]); nr+=1
    P.append(('참고: '+r if r else '',flow(s),s))
print('도감',len(P),'참고 있음',nr)
for i,x in enumerate(split(P,10)): put(f'p{i}',x)
json.dump(IDX,open('work/tr/in/body.json','w',encoding='utf8'),ensure_ascii=False)
