"""PPC 역어셈: pd.py 주소 개수 | pd.py call 주소 (호출하는 곳 찾기)"""
import sys,struct; sys.path.insert(0,'tools/py'); import dol
D=dol.Dol('work/orig/main.dol')
def st(a):
    o=D.a2o(a) if a>0x80000000 else None
    if o is None: return ''
    b=D.d[o:o+60]; e=b.find(b'\0'); return repr(b[:e].decode('cp932','ignore')) if e>2 and all(c>31 for c in b[:e]) else ''
def dis(A,n):
    hi={}
    for i in D.dis(A,n):
        p=i.op_str.replace('(',', ').replace(')','').split(', '); x=''
        try:
            if i.mnemonic=='lis': hi[p[0]]=(int(p[1],0)&0xffff)<<16
            elif i.mnemonic=='addi' and p[1] in hi: v=(hi[p[1]]+int(p[2],0))&0xffffffff; x=hex(v)+' '+st(v); hi[p[0]]=v
            elif i.mnemonic in('lwz','lbz','lhz','stw','stb','sth','lwzu') and p[2] in hi: x=hex((hi[p[2]]+int(p[1],0))&0xffffffff)
        except Exception: pass
        print(hex(i.address),i.mnemonic,i.op_str,x)
def calls(t):
    r=[]
    for off,ad,sz in D.text():
        for o in range(0,sz,4):
            w=struct.unpack_from('>I',D.d,off+o)[0]
            if w>>26==18 and w&3!=2:
                d=w&0x3fffffc; d-=(d&0x2000000)*2
                if ad+o+d==t: r.append(hex(ad+o)+('' if w&1 else ' b'))
    return r
if sys.argv[1]=='call': print(calls(int(sys.argv[2],16)))
else: dis(int(sys.argv[1],16),int(sys.argv[2]))
