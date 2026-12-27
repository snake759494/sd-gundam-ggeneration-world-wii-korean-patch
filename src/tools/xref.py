"""상수 추적으로 주소를 쓰는 곳 찾기: xref.py 주소…"""
import sys,struct; sys.path.insert(0,'tools/py'); import dol
D=dol.Dol('work/orig/main.dol'); d=bytes(D.d); T={int(x,16) for x in sys.argv[1:]}
for off,ad,sz in D.text():
    R={}
    for o in range(0,sz,4):
        w=struct.unpack_from('>I',d,off+o)[0]; op=w>>26; rd=w>>21&31; ra=w>>16&31; im=(w&0xffff)-((w&0x8000)<<1)
        if w==0x4e800020: R={}
        elif op==15: R[rd]=((w&0xffff)<<16) if ra==0 else ((R[ra]+(im<<16))&0xffffffff if R.get(ra) is not None else None)
        elif op==14:
            v=((R[ra]+im)&0xffffffff) if ra and R.get(ra) is not None else (im&0xffffffff if ra==0 else None)
            if v in T: print(hex(v),'<-',hex(ad+o))
            R[rd]=v
        elif op==31 and (w>>1&0x3ff)==444 and rd==(w>>11&31): R[ra]=R.get(rd)
        elif op in(32,34,40): R[rd]=None
        elif op==18 and w&1:
            for k in range(3,13): R[k]=None
