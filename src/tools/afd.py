"""AFD 글꼴(24x24, 2비트 4계조, 0바이트 반복 압축) 읽기·쓰기"""
import struct,numpy as np
D=0xa990
class Afd:
    def __init__(s,b):
        s.b=b; s.end=struct.unpack_from('>I',b,8)[0]; s.rg=[struct.unpack_from('>HHI',b,0x38+8*i) for i in range(7)]
        s.slots=[]; 
        for a,e,o in s.rg: s.slots+=[(a+i,o+4*i) for i in range(e-a+1)]
        s.pos=dict(s.slots); s.off={c:struct.unpack_from('>I',b,o)[0]&0xffffff for c,o in s.slots}
    def raw(s,c):
        p=D+s.off[c]; o=bytearray()
        while len(o)<144:
            v=s.b[p]
            if v==0: o+=bytes(s.b[p+1]); p+=2
            else: o.append(v); p+=1
        assert len(o)==144; return bytes(o)
    def glyph(s,c):
        a=np.frombuffer(s.raw(c),np.uint8).reshape(24,6); return np.stack([(a>>(2*k))&3 for k in range(4)],-1).reshape(24,24)
def pack(g):
    g=np.asarray(g,np.uint8).reshape(24,6,4); a=(g[...,0]|g[...,1]<<2|g[...,2]<<4|g[...,3]<<6).tobytes(); o=bytearray(); i=0
    while i<144:
        if a[i]: o.append(a[i]); i+=1
        else:
            j=i
            while j<144 and a[j]==0 and j-i<255: j+=1
            o+=bytes([0,j-i]); i=j
    return bytes(o)
def build(b,new):
    """new {코드: 24x24 배열(0~3)}. 나머지는 원래 그대로, 자료를 다시 쌓는다"""
    f=Afd(b); head=bytearray(b[:D]); data=bytearray(); seen={}
    for c,o in f.slots:
        r=pack(new[c]) if c in new else pack(f.glyph(c))
        if r not in seen: seen[r]=len(data); data+=r
        struct.pack_into('>I',head,o,0x40000000|seen[r])
    data+=b'\0'*(-len(data)%16); body=bytes(head)+bytes(data); return body[:8]+struct.pack('>I',len(body))+body[12:]+b[f.end:]
