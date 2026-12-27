"""용어 통일 검사: gloss2 의 원어가 원문에 있는데 번역에 그 표기가 없는 경우를 모음"""
import json,re,glob,collections,unicodedata,sys
B=json.load(open('work/tr/in/body.json',encoding='utf8')); O={}
for p in glob.glob('work/tr/out/[tcbup][0-9]*.txt'):
    for l in open(p,encoding='utf8'):
        if '\t' in l: a,b=l.rstrip('\n').split('\t',1); O[a.strip()]=b
nz=lambda s:re.sub(r'[\s・·\-=＝]','',unicodedata.normalize('NFKC',s)).lower()
G={}
for l in open('work/tr/gloss2.txt',encoding='utf8'):
    a=re.split(r'\t|=',l.rstrip('\n'),maxsplit=1)
    if len(a)==2: G.setdefault(a[0],[]).append(a[1])
K=sorted([k for k in G if len(k)>=3 and re.search('[ァ-ヶ一-龥]',k)],key=len,reverse=True)
T={i:re.sub(r'\$[a-z]\d*|\\n|\n','',v[1]) for i,v in B.items()}
M=collections.defaultdict(list); C=collections.Counter()
rx=re.compile('|'.join(map(re.escape,K)))
for i,s in T.items():
    if i not in O: continue
    o=nz(O[i].replace('\\n','').replace('|',''))
    for k in set(rx.findall(s)):
        C[k]+=1
        if not any(nz(re.sub(r'[（(［\[].*','',g)) in o for g in G[k]): M[k].append(i)
if __name__=='__main__':
    print(len(O),len(B),len(M),sum(map(len,M.values())))
    for k,v in sorted(M.items(),key=lambda x:-len(x[1])): print(k,G[k][0],f'{len(v)}/{C[k]}',*v[:4],sep=' ',end=' ¦ ')
