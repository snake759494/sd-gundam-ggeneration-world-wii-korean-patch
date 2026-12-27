"""용어집에 없는 가타카나·한자어의 표기 갈림: 번역들에서 가장 많이 겹치는 한글 조각을 찾고 빠진 줄을 보고"""
import sys; sys.path.insert(0,'tools/py'); from terms import *
S={}
for i,s in T.items():
    if i in O:
        s2=rx.sub('□',s)
        for w in set(re.findall(r'[ァ-ヶー]{3,}|[一-龥]{3,}',s2)): S.setdefault(w,[]).append(i)
def subs(o):
    o=re.sub(r'[^가-힣A-Za-z0-9]','',nz(o)); r=set()
    for n in range(2,8):
        for a in range(len(o)-n+1): r.add(o[a:a+n])
    return r
bg=collections.Counter(); 
for o in O.values(): bg.update(subs(o))
N=len(O); out=[]
for w,L in S.items():
    if len(L)<2: continue
    c=collections.Counter()
    for i in L: c.update(subs(O[i]))
    import math
    # 이 낱말에서 유난히 잦은 조각
    def sc(t,n): return n*math.log(N*n/len(L)/bg[t]+1e-9)+len(t)*0.05
    t,n=max(((t,n) for t,n in c.items() if n>1),key=lambda x:sc(*x),default=(None,0))
    if n<len(L):
        miss=[i for i in L if t is None or t not in subs(O[i])]
        out.append((w,t,n,len(L),miss))
out.sort(key=lambda x:-x[3])
if __name__=='__main__':
    print(len(S),len(out)); K=re.compile('[ァ-ヶ]')
    a=[x for x in out if K.search(x[0])]
    print(len(a)); print(' ¦ '.join(f'{w}:{t} {n}/{m} {" ".join(ms[:5])}' for w,t,n,m,ms in a))
