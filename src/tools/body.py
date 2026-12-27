"""본문 합치기: in/body.json + out/*.txt -> ko/body.json, ko/credit.json / 표기 통일은 FIX (names.json 에도 적용)"""
import sys,json,re,glob,unicodedata; sys.path.insert(0,'tools/py')
from packt import back
FIX=[('매드록','마드록'),('말레트','마렛'),(r'시작 ([0-9０-９]+)호기',r'시작\1호기'),('목성 제국','목성제국'),('모르겐레테','모르겐뢰테'),('사테리콘|새털리콘','새틀리콘'),('겔라트','게라트'),('잉글렛사','잉그렛사'),
 ('갈다급','가루다급'),('그립스 전쟁','그립스 전역'),('검은 역사','흑역사'),('라비앙로즈','라비앙 로즈')]
def fix(s):
    for a,b in FIX: s=re.sub(a,b,s)
    return s
W=lambda s:sum(1 if ord(c)<128 else 2 for c in s)
def half(s):
    """전각 영숫자·공백 → 반각. $코드·［＋…］ 꼬리표는 그대로"""
    P=re.split(r'(\$\([^)]*\)|\$[a-z]\([^)]*\)|［[^］]*］|@\([^)]*\))',s)
    f=lambda c:unicodedata.normalize('NFKC',c) if '０'<=c<='９' or 'Ａ'<=c<='Ｚ' or 'ａ'<=c<='ｚ' or c in '！？．，％／＋－＆' else c
    return ''.join(p if i%2 else ''.join(map(f,p)) for i,p in enumerate(P))
def wrap(s,w=42):
    o=[]
    for par in s.split('\n'):
        l=''
        for t in re.findall(r'\S+\s*',par) or ['']:
            if W((l+t).rstrip())<=w: l+=t; continue
            if l: o.append(l.rstrip()); l=''
            while W(t.rstrip())>w:
                k=1
                while W(t[:k+1])<=w: k+=1
                o.append(t[:k]); t=t[k:]
            l=t
        o.append(l.rstrip())
    return '\n'.join(o)
def main():
    B=json.load(open('work/tr/in/body.json',encoding='utf8')); O={}; R={}
    for p in glob.glob('work/tr/out/[tcbup][0-9]*.txt'):
        for l in open(p,encoding='utf8'):
            if '\t' in l: a,b=l.rstrip('\n').split('\t',1); O[a.strip()]=b
    assert set(O)==set(B),(len(O),len(B)); over=[]
    for i,(k,j) in B.items():
        t=re.sub('"(상하|좌우)',r'" \1',half(fix(O[i]))); n=k[0]
        if n in 'tc': r=back(j,t)
        elif n=='b': r=back(j,t,'\n')
        elif n=='u': r=t.replace('\\n','\n')
        else: r=wrap(t.replace('\\n','\n'))
        if n in 'tcb':
            m=lambda s:sorted(re.findall(r'\$(?:i\d|\(|e)',s))
            if m(r)!=m(j): over.append((i,'코드',r))
        R[j]=r
    json.dump(R,open('work/tr/ko/body.json','w',encoding='utf8'),ensure_ascii=False,indent=0)
    print('본문',len(R),'코드 다름',len(over),over[:3])
    N={k:fix(v) for k,v in json.load(open('work/tr/ko/names.json',encoding='utf8')).items()}
    N={k:half(v) for k,v in N.items()}; json.dump(N,open('work/tr/ko/names.json','w',encoding='utf8'),ensure_ascii=False,indent=0)
    # 스태프롤
    I=json.load(open('work/tr/in/r0.json',encoding='utf8')); r0={}
    for p in glob.glob('work/tr/out/r0_*.txt'):
        for l in open(p,encoding='utf8'):
            if '\t' in l: a,b=l.rstrip('\n').split('\t',1); r0[I[int(a)]]=half(fix(b))
    c={}
    for l in json.load(open('work/tr/credit_lines.json',encoding='utf8')):
        s=l.strip('　'); 
        if not s or s[0]=='$' or l in c: continue
        t=r0[s]; a,_,b=t.partition('　'); ja=s.partition('　')[0]
        lead=len(l)-len(l.lstrip('　'))
        if b and lead+len(ja)==17: 
            sp=34-W(a); x='　'*(sp//2)+' '*(sp%2)+a+'　'+b
        elif lead==18: x='　'*18+t   # 앞줄 이름에 맞춘 이어지는 이름
        else: sp=max(0,70-W(t))//2; x='　'*(sp//2)+' '*(sp%2)+t
        x+='　'*((70-W(x))//2); c[l]=x
    json.dump(c,open('work/tr/ko/credit.json','w',encoding='utf8'),ensure_ascii=False,indent=0); print('스태프롤',len(c)); print('\n'.join(list(c.values())[1:9])); print([W(x) for x in c.values() if W(x)>70])
if __name__=='__main__': main()
