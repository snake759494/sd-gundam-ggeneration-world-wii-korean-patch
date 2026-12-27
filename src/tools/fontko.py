"""한글 24x24 2비트 글자 만들기 + 대리 한자 배정"""
import sys,os,json,numpy as np; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from PIL import Image,ImageDraw,ImageFont
FT='NanumSquareNeo-cBd.ttf'; SZ=25.0; S=8
def glyph(ch,ft=FT,sz=SZ,cw=24,dy=0.,_c={}):
    k=(ft,sz); f=_c.get(k) or _c.setdefault(k,ImageFont.truetype(ft,sz*S)); 
    if (k,'m') not in _c: b=f.getbbox('를뷁',anchor='ls'); _c[k,'m']=(b[1]+b[3])/2
    im=Image.new('L',(24*S,24*S)); d=ImageDraw.Draw(im); adv=f.getlength(ch); d.text(((cw*S-adv)/2,12*S-_c[k,'m']+dy*S),ch,font=f,fill=255,anchor='ls')
    a=np.asarray(im,float).reshape(24,S,24,S).mean((1,3))/255; return np.clip(np.floor(a**.85*3+.5),0,3).astype(np.uint8)
def pool():
    """대신 쓸 한자 코드(2수준 + 드문 1수준). 글꼴 표 안에 있는 것만"""
    r=[]
    for hi in list(range(0x99,0xA0))+list(range(0xE0,0xEB))+[0x98]:
        for lo in list(range(0x40,0x7F))+list(range(0x80,0xFD)):
            c=hi<<8|lo
            if c<0x989f or c>0xeaa4 or 0x9ffc<c<0xe040: continue
            if lo in(0x5c,0x24,0x25,0x40,0x22,0x5b,0x5d,0x7b,0x7c,0x7d,0x5e,0x60,0x23): continue
            try:
                if len(bytes([hi,lo]).decode('cp932'))==1: r.append(c)
            except UnicodeDecodeError: pass
    return r
