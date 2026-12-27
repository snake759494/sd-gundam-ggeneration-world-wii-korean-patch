"""font.brfna 한글화. 2수준 한자 글리프를 한글로 바꾸고, 한글 유니코드도 같은 글리프로 잇는다.
출력: work/patch/files/DATA/font.brfna, work/tr/hmap.json(한글->대리 한자)"""
import sys,os,struct,json,glob
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, brfna, gx
from PIL import Image,ImageDraw,ImageFont
from concurrent.futures import ProcessPoolExecutor
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
SRC=ROOT+'work/x/DATA/files/DATA/font.brfna'; OUT=ROOT+'work/patch/files/DATA/font.brfna'
FONT=ROOT+'NanumSquareNeo-dEb.ttf'; SZ=float(os.environ.get('SZ','20.4')); S=8; ADV=int(os.environ.get('ADV','20'))
CW,CH=24,27
def hangul():
    H=[]
    for a in range(0xB0,0xC9):
        for b in range(0xA1,0xFF):
            H.append(bytes([a,b]).decode('euc-kr'))
    ex=set()
    for f in glob.glob(ROOT+'work/tr/out_*.tsv')+glob.glob(ROOT+'work/tr/names*.txt')+glob.glob(ROOT+'work/tr/extra*.txt'):
        ex|={c for c in open(f,encoding='utf-8').read() if '가'<=c<='힣'}
    return H+sorted(ex-set(H))
def sur(M,n):
    r=[]
    for hi in list(range(0x98,0xA0))+list(range(0xE0,0xEB)):
        for lo in range(0x40,0xFD):
            if lo==0x7F or lo in (0x5C,0x5E,0x7B,0x7C,0x7D): continue
            if (hi<<8|lo)<0x989F: continue
            try: c=bytes([hi,lo]).decode('cp932')
            except UnicodeDecodeError: continue
            if len(c)==1 and ord(c) in M: r.append(c)
    assert len(r)>=n,(len(r),n); return r[:n]
def glyph(ch,f):
    W,H=CW*S,CH*S
    m=Image.new('L',(W,H)); d=ImageDraw.Draw(m)
    d.text((10.1*S,21*S-int(1.2*S)),ch,font=f,fill=255,anchor='ms',stroke_width=0)
    a=np.asarray(m)>127
    import cv2
    r=int(1.9*S); k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1))
    o=cv2.dilate(a.astype(np.uint8)*255,k)
    ds=lambda x:np.asarray(x,float).reshape(CH,S,CW,S).mean((1,3))/255
    F=ds(a*255); A=ds(o); I=np.where(A>0,F/np.maximum(A,1e-6),0)
    return np.dstack([I,I,I,A])*255
def encIA4(im):
    I=((im[...,0].astype(int)*15+127)//255); A=((im[...,3].astype(int)*15+127)//255); v=(A<<4|I).astype(np.uint8)
    h,w=v.shape; return v.reshape(h//4,4,w//8,8).transpose(0,2,1,3).tobytes()
def job(a):
    i,raw,gl=a
    im=gx.decode(brfna.huf8_dec(raw),128,256,2)
    if gl:
        f=ImageFont.truetype(FONT,SZ*S)
        for c,ch in gl:
            x=1+c%5*25; y=1+c//5*28; im[y:y+CH,x:x+CW]=np.clip(glyph(ch,f)+.5,0,255).astype(np.uint8)
    d=encIA4(im); e=brfna.huf8_enc(d); assert brfna.huf8_dec(e)==d; return e
def main():
    b=open(SRC,'rb').read(); M=brfna.cmap(b); H=hangul(); K=sur(M,len(H)); hm=dict(zip(H,K))
    json.dump(hm,open(ROOT+'work/tr/hmap.json','w',encoding='utf-8'),ensure_ascii=False)
    p=0x5a0; raw=[]
    for i in range(162):
        n=struct.unpack_from('>I',b,p)[0]; raw.append(b[p+4:p+4+n]); p+=4+n
    cwd=bytearray(b[p:p+0x5570]); G={}
    for h,k in hm.items():
        g=M[ord(k)]; G.setdefault(g//45,[]).append((g%45,h)); struct.pack_into('>bBb',cwd,16+3*g,0,ADV,ADV)
    import namekey
    for k,h in namekey.table().items():   # 이름 입력용: 가나 자리에 한글
        if ord(k) in M: g=M[ord(k)]; G.setdefault(g//45,[]).append((g%45,h)); struct.pack_into('>bBb',cwd,16+3*g,0,ADV,ADV)
        else: print('글꼴에 없는 가나',k)
    jobs=[(i,raw[i],G.get(i,[])) for i in range(162)]; 
    with ProcessPoolExecutor(3) as ex: new=list(ex.map(job,[j for j in jobs if j[2]]))
    it=iter(new); enc=[next(it) if j[2] else j[1] for j in jobs]
    body=b''.join(struct.pack('>I',len(e))+e for e in enc)
    head=bytearray(b[:0x5a0]); d=len(body)-(p-0x5a0)
    # 마지막 CMAP
    bl=brfna.blocks(b); m,q,s=bl[-1]; n=struct.unpack_from('>H',b,q+20)[0]
    ent=[struct.unpack_from('>HH',b,q+22+4*i) for i in range(n)]
    ent=sorted(ent+[(ord(h),M[ord(k)]) for h,k in hm.items()])
    c=b[q:q+20]+struct.pack('>H',len(ent))+b''.join(struct.pack('>HH',*e) for e in ent); c+=b'\0'*(-len(c)%4)
    c=c[:4]+struct.pack('>I',len(c))+c[8:]
    mid=bytearray(b[p+0x5570:q])
    # 연결 포인터 이동
    o=0
    while o<len(mid):
        nx=struct.unpack_from('>I',mid,o+16)[0]; struct.pack_into('>I',mid,o+16,nx+d); o+=struct.unpack_from('>I',mid,o+4)[0]
    t=0x5a0-0x570; struct.pack_into('>I',head,0x574,t+len(body))
    for a in (0x564,0x568): struct.pack_into('>I',head,a,struct.unpack_from('>I',head,a)[0]+d)
    for i,e in enumerate(enc): struct.pack_into('>I',head,0x40+4*i,len(e)) 
    tab=0x40+4*162; assert struct.unpack_from('>I',head,tab)[0]==0x5570
    struct.pack_into('>I',head,tab+4*22,len(c))
    r=bytes(head)+body+bytes(cwd)+bytes(mid)+c
    r=r[:8]+struct.pack('>I',len(r))+r[12:]
    os.makedirs(os.path.dirname(OUT),exist_ok=True); open(OUT,'wb').write(r)
    assert brfna.cmap(r)[ord('가')]==M[ord(hm['가'])]; print(len(H),len(b),len(r),[(x[0],hex(x[1])) for x in brfna.blocks(r)][-2:])
if __name__=='__main__': main()
