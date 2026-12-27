"""동영상 자막: work/tr/mov/이름.txt(시작-끝 [T] 글) -> work/patch/data/movie/이름.sfd
자막이 있는 GOP 구간만 다시 인코딩하고, 구간의 바이트 수를 원본과 똑같이 맞춘다"""
import sys,re,os,subprocess,numpy as np; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import sfd,imageio_ffmpeg
from PIL import Image,ImageDraw,ImageFont
from multiprocessing import Pool
FF=imageio_ffmpeg.get_ffmpeg_exe(); W,H=640,448; FPS=30
def text(t,title):
    f=ImageFont.truetype('NanumSquareNeo-cBd.ttf',(17 if title else 24)*4); L=t.split('\\n'); a=np.zeros((H*4,W*4),np.uint8); im=Image.new('L',(W*4,H*4),0); o=Image.new('L',(W*4,H*4),0); d=ImageDraw.Draw(im); e=ImageDraw.Draw(o)
    for i,l in enumerate(L):
        y=(384 if title else 390-30*(len(L)-1-i))*4
        d.text((W*2,y),l,font=f,fill=255,anchor='ms'); e.text((W*2,y),l,font=f,fill=255,anchor='ms',stroke_width=9)
    return [np.asarray(q.resize((W,H),Image.BOX)).astype(np.float32)/255 for q in(im,o)]
def scan(es):
    S=[m.start() for m in re.finditer(b'\0\0\1\xb3',es)]; G=[]
    for i,a in enumerate(S):
        b=S[i+1] if i+1<len(S) else len(es); P=[m.start()+a for m in re.finditer(b'\0\0\1\0',es[a:b])]
        G.append((a,b,[(((es[p+4]<<2)|es[p+5]>>6),es[p+5]>>3&7) for p in P]))
    return G
LIM=7
INTRA=[8,16,16,19,16,19,22,22,22,22,22,22,26,24,26,27,27,27,26,26,26,26,27,27,27,29,29,29,34,34,34,29,29,29,27,27,29,29,32,32,34,34,37,38,37,35,35,34,35,38,38,40,40,40,48,48,46,46,56,56,58,69,69,83]
def enc(F,types,q):
    """화면 종류(I/P/B)를 원본과 똑같이 지정해 인코딩 -> 화면별 자료(부호화 순서)"""
    import av; from av.video.frame import PictureType as PT; from fractions import Fraction
    c=av.CodecContext.create('mpeg1video','w'); c.width,c.height=W,H; c.pix_fmt='yuv420p'; c.framerate=Fraction(FPS); c.time_base=Fraction(1,FPS); c.gop_size=600; c.max_b_frames=2; c.bit_rate=20000000; c.thread_count=1
    c.qmin=q; c.qmax=q
    c.options={'sc_threshold':'1000000000','mbd':'rd','trellis':'1','b_strategy':'0'}; r=[]
    for k,a in enumerate(F):
        f=av.VideoFrame(W,H,'yuv420p'); o=0
        for i,pl in enumerate(f.planes):
            w,h=(W,H) if i==0 else (W//2,H//2); z=np.zeros((h,pl.line_size),np.uint8); z[:,:w]=a[o:o+w*h].reshape(h,w); pl.update(z.tobytes()); o+=w*h
        f.pts=k; f.time_base=c.time_base; f.pict_type=PT[types[k]]; r+=[bytes(p) for p in c.encode(f)]
    r+=[bytes(p) for p in c.encode(None)]; return r
def bad_block(x,F,ref):
    """인코딩한 것을 다시 풀어 가장 크게 어긋난 8x8 블록의 평균 오차 (계수 넘침 검사)"""
    import av
    c=av.CodecContext.create('mpeg1video','r'); c.thread_count=1; r=[]
    for p in x: r+=c.decode(av.Packet(p))
    r+=c.decode(None); S=([ref] if ref is not None else [])+list(F); assert len(r)==len(S),(len(r),len(S)); m=0
    for f,a in zip(r,S):
        o=0
        for i,pl in enumerate(f.planes):
            w,h=(W,H) if i==0 else (W//2,H//2); d=np.abs(np.frombuffer(pl,np.uint8).reshape(-1,pl.line_size)[:h,:w].astype(np.int16)-a[o:o+w*h].reshape(h,w)); o+=w*h
            m=max(m,d.reshape(h//8,8,w//8,8).mean((1,3)).max())
    return float(m)
def pics(es):
    """[(시작, 종류, 표시번호)] 과 GOP 시작/닫힘"""
    return [(m.start(),'?IPB'[es[m.start()+5]>>3&7],es[m.start()+4]<<2|es[m.start()+5]>>6) for m in re.finditer(b'\0\0\1\0',es)]
def one(n):
    import threading
    d=open(f'work/mov/{n}.sfd','rb').read(); es=sfd.video_es(d); body=es[:-4] if es.endswith(b'\0\0\1\xb7') else es; G=scan(body); PP=pics(body); sub=[]
    for l in open(f'work/tr/mov/{n}.txt',encoding='utf8'):
        m=re.match(r'([\d.]+)-([\d.]+) (T )?(.+)',l.strip())
        if m: sub.append((round(float(m[1])*FPS),round(float(m[2])*FPS),text(m[4],bool(m[3])),bool(m[3])))
    st=[0]
    for g in G: st.append(st[-1]+len(g[2]))
    N=st[-1]; assert N==len(PP); closed=[bool(body[body.index(b'\0\0\1\xb8',a)+7]&0x40) for a,_,_ in G]; closed[0]=True; cl=[i for i,c in enumerate(closed) if c]+[len(G)]
    need=[any(s<st[i+1]+1 and e>st[i]-1 for s,e,*_ in sub) for i in range(len(G))]; R=[]; i=0
    while i<len(G):
        if need[i]:
            j=i
            while j+1<len(G) and need[j+1] and j-i<7: j+=1
            R.append((i,j)); i=j+1
        else: i+=1
    raw=subprocess.Popen([FF,'-v','error','-f','mpegvideo','-i','-','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','yuv420p','-'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    def feed():
        try: raw.stdin.write(es); raw.stdin.close()
        except OSError: pass
    threading.Thread(target=feed,daemon=True).start()
    FS=W*H*3//2; pos=0; prev=None; out=bytearray(es); info=[]
    for a,b in R:
        f0,f1=st[a],st[b+1]
        while pos<f0: prev=np.frombuffer(raw.stdout.read(FS),np.uint8); pos+=1
        F=np.frombuffer(raw.stdout.read(FS*(f1-f0)),np.uint8).copy().reshape(-1,FS); pos=f1; assert len(F)==f1-f0
        for s,e,(t,o),ti in sub:
            y0=np.where(o.max(1)>0)[0]; y0,y1=y0[0]//2*2,y0[-1]//2*2+2; T,O=t[y0:y1],o[y0:y1]; oc=O.reshape((y1-y0)//2,2,W//2,2).mean((1,3))
            for k in range(max(s,f0),min(e,f1)):
                al=min(1,(k-s+1)/(12 if ti else 4),(e-k)/(12 if ti else 4)); q=F[k-f0]; Y=q[:W*H].reshape(H,W)[y0:y1]; v=Y*(1-O*al)+16*O*al; Y[:]=np.clip(np.rint(v+(235-16)*T*al),0,255)
                for c in range(2):
                    C=q[W*H+c*W*H//4:W*H+(c+1)*W*H//4].reshape(H//2,W//2)[y0//2:y1//2]; C[:]=np.rint(C*(1-oc*al)+128*oc*al)
        ty=[None]*(f1-f0)
        for g in range(a,b+1):
            for k in range(st[g],st[g+1]): ty[st[g]-f0+PP[k][2]]=PP[k][1]
        ref=None if closed[a] else prev; prev=F[-1].copy()   # 열린 GOP 는 앞 화면을 참조하므로 함께 인코딩한 뒤 버림
        want=[PP[k][1:] for k in range(f0,f1)]; lim=[PP[k+1][0] if k+1<N else len(body) for k in range(f0,f1)]; heads=[]
        for g in range(a,b+1): lim[st[g+1]-1-f0]=G[g][1]   # GOP 끝은 다음 머리의 시작까지
        for k in range(f0,f1): heads.append(k in set(st[a:b+1]))
        cache={}; done=None; bad=None; x=[]
        for lat,qs in((32768,(2,3,4,5,6)),(131072,(2,3,4,5,6)),(32768,(5,6,7,8)),(393216,(2,3,4,5,6,8,10)),(393216,(12,14,17,20,25,31))):
            for q in qs:
                if q not in cache:
                    y=enc(F,ty,q) if ref is None else enc([ref,*F],['I']+ty,q); err=bad_block(y,F,ref)
                    cache[q]=(y if ref is None else y[1:],err)
                if cache[q][1]>LIM: continue
                x,err=cache[q]; assert len(x)==f1-f0; z=bytearray(); o0=G[a][0]; ok=True
                for k,p in enumerate(x):
                    j=p.index(b'\0\0\1\0'); s1=p.index(b'\0\0\1\1'); t='?IPB'[p[j+5]>>3&7]; assert t==want[k][0],(n,k,t,want[k])
                    og=es[PP[f0+k][0]:PP[f0+k][0]+64]; u=og.index(b'\0\0\1\1')
                    ph=bytearray(p[j:s1]); assert len(ph)<=16; tr=want[k][1]; ph[4]=tr>>2; ph[5]=(tr&3)<<6|ph[5]&0x3f
                    m=og.find(b'\0\0\1\xb2'); ud=og[m:u] if 0<m<u else b''
                    if heads[k]:   # 시퀀스·GOP 머리는 원본 그대로, 양자화 표만 인코더의 기본 표로
                        g=next(g for g in range(a,b+1) if st[g]==f0+k); h=bytearray(es[G[g][0]:PP[f0+k][0]])
                        v=int.from_bytes(h[:140],'big'); L=140*8
                        # 원본: 두 표를 모두 담음(64바이트+64바이트)
                        base=v>>(L-94)<<(L-94); bits=1
                        for w in INTRA: bits=bits<<8|w
                        bits=bits<<1|1
                        for w in range(64): bits=bits<<8|16
                        assert (v>>(L-95))&1 and (v>>(L-95-513))&1; h[:140]=(base|bits<<(L-94-1026)).to_bytes(140,'big'); z+=h
                    z+=ph+ud+p[s1:]
                    e=lim[k]-o0
                    if len(z)>e+(lat if k+1<len(x) else 0): ok=False; bad=(q,lat,k,len(z),e); break
                    z+=bytes(max(0,e-len(z)))
                if ok and len(z)==lim[-1]-o0: done=(q,lat,round(err,1)); break
            if done: break
        assert done,(n,a,b,'맞는 품질 없음',bad,[len(p) for p in x][:40]); out[o0:o0+len(z)]=z; info.append((round(f0/30,1),round(f1/30,1),*done))
    raw.kill(); assert len(out)==len(es); G2=scan(bytes(out)); assert [g[:2]+(g[2],) for g in G2][-1][2] is not None and [[y for y in g[2]] for g in G2]==[g[2] for g in scan(es)],(n,'구조가 달라짐'); os.makedirs('work/patch/data/movie',exist_ok=True); r=sfd.put_video_es(d,bytes(out)); assert len(r)==len(d); open(f'work/patch/data/movie/{n}.sfd','wb').write(r); return n,info
if __name__=='__main__':
    L=sys.argv[1:] or [os.path.basename(p)[:-4] for p in sorted(__import__('glob').glob('work/tr/mov/*.txt'))]
    with Pool(4) as P:
        for r in P.imap_unordered(one,L): print(*r,flush=True)
