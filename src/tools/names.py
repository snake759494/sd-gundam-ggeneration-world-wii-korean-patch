"""이름류 번역 합치기 -> work/tr/ko/names.json, work/tr/gloss2.txt"""
import sys,json,re,os; sys.path.insert(0,'tools/py'); import check
L=json.load(open('work/tr/in/n.json',encoding='utf8')); K={}
for n in('n0','n1','n2','n3'): K.update(check.load(n))
FIX=[('큐벨레이','큐베레이'),('화이트 팡','화이트 팽'),('데라즈','델라즈'),('건더리움','건다리움'),('改','개'),('메가입자포','메가 입자포')]
def fx(s):
    for a,b in FIX: s=s.replace(a,b)
    return s
A=json.load(open('work/tr/auto_names.json',encoding='utf8')); R={a:fx(b) for a,b in A.items()}
for i,j in enumerate(L): R[j]=fx(K[i]).replace('\\n','\n')
bad={j:k for j,k in R.items() if re.search('[ぁ-ゖァ-ヺ一-鿿]',k)}
G={}
for l in open('work/tr/gloss.txt',encoding='utf8'):
    if '=' in l: a,b=l.rstrip('\n').split('=',1); G[a]=fx(b)
q=lambda s:re.sub(r'[\s　]','',s)
dif=[(j,G[j],k) for j,k in R.items() if j in G and q(G[j])!=q(k)]
for j,k in R.items(): G[j]=k.replace('\n',' ')
os.makedirs('work/tr/ko',exist_ok=True); json.dump(R,open('work/tr/ko/names.json','w',encoding='utf8'),ensure_ascii=False,indent=0)
open('work/tr/gloss2.txt','w',encoding='utf8').write(''.join(f'{a}={b}\n' for a,b in G.items()))
if __name__=='__main__': print(len(R),len(G),'한자 남음',list(bad.items())[:20],'다름',len(dif),dif[:40])
