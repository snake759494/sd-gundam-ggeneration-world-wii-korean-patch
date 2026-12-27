"""연출 장면(SSAD) 읽기·부품 덧붙이기. 부품 76바이트=[이름,그림번호,l,r,t,b,원점x,원점y,부모,번호, 속성(10 우선순위,11 X,12 Y,13 각도,14·15 배율,16 투명도,17 숨김,18 사용자값)]
속성={키 위치,개수}, 키 8바이트={프레임,값}. 화면은 480x272, 초당 30장"""
import struct
W=lambda s,a,k=1:struct.unpack_from(f'>{k}I',s,a)
F=lambda x:struct.unpack('>f',struct.pack('>I',x))[0]
def cz(s,a): return s[a:s.index(b'\0',a)].decode('cp932','replace')
def load(s):
    r=W(s,8)[0]; n=W(s,r+4)[0]; pp,pc=W(s,0x20,2); P=[W(s,pp+i*76,19) for i in range(pc)]
    return dict(reloc=r,R=list(W(s,r+8,n)),fps=W(s,0x14)[0],end=W(s,0x18)[0],pp=pp,parts=P)
def keys(s,p): k,c=W(s,p,2); return [(W(s,k+8*i)[0],W(s,k+8*i+4)[0]) for i in range(c)]
