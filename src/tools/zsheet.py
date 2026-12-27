"""z.pkl 안 그림 모아보기: zsheet.py 결과접두 정규식 [시작 개수] [축소폭]"""
import sys,re,pickle; sys.path.insert(0,'tools/py'); import txd,sheet
D,_=pickle.load(open(__import__('os').environ.get('ZP','work/z.pkl'),'rb')); it=[]; a=sys.argv; s0,n0=(int(a[3]),int(a[4])) if len(a)>4 else (0,9999); mw=int(a[5]) if len(a)>5 else 760
L=sorted((v for v in D.values() if v[2] is not None and re.search(a[2],v[1][0]+'|'+v[0])),key=lambda v:(v[1][0],v[0]))
print(len(L))
for f,ps,d in L[s0:s0+n0]:
    for t in txd.ents(d):
        if t[2]*t[3]==0: continue
        im=sheet.comp(txd.decode(d,t))
        if im.width>mw: im=im.resize((mw,max(1,im.height*mw//im.width)))
        it.append((ps[0].split('/')[-1][:-4][:12]+':'+f[:-4][-14:]+f'#{t[0]}',im))
print(sheet.sheets(it,a[1],1500,1500,mw))
