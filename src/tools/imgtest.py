"""규격대로 그린 결과를 확대해 보기: imgtest.py 결과접두 배율 [이름정규식]"""
import sys,re; sys.path.insert(0,'tools/py'); import imgko,txd,sheet; from ruler import rule; from boxes import load
it=[]
for n,L in imgko.specs().items():
    if len(sys.argv)>3 and not re.search(sys.argv[3],n): continue
    r,i=n.split('#'); p,b=load(r); b=bytearray(b); t=txd.ents(bytes(b))[int(i)]; a=txd.decode(bytes(b),t).copy(); o=a.copy()
    for bx,tx,op in L: imgko.draw(a,bx,tx,op)
    e=imgko.encode(b,t,o,a); im=sheet.comp(txd.decode(bytes(b),t)); it.append((f'{n} err{e:.1f}',rule(im,int(sys.argv[2]))))
print(sheet.sheets(it,sys.argv[1],1600,1600,1600))
