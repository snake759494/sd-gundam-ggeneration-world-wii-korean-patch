"""스테이지 자동 훑기: auto.py 스테이지 [최대캡처]  -> work/cap/st번호_*.png (바뀐 화면만 모음)
조작 차례(대화 없음이 이어짐)가 되면 클리어 치트를 써서 클리어 대사까지 진행"""
import sys,os,time; sys.path.insert(0,'tools/py'); import emu,play,mem,jump,numpy as np
from PIL import Image,ImageDraw
def grab():
    import io,contextlib
    with contextlib.redirect_stdout(io.StringIO()): emu.shot(f'work/cap/_a{emu.INST}.png')
    return Image.open(f'work/cap/_a{emu.INST}.png').convert('RGB')
def box(im):
    """대화창이 떠 있는가: 아래쪽 창 테두리 안의 흰 글자 양"""
    a=np.asarray(im.resize((778,448)).crop((20,290,520,430))).astype(int); w=(a.min(2)>235); return w.sum()
def sheet(I,name,cols=5,sc=.4):
    w,h=int(778*sc),int(448*sc); r=-(-len(I)//cols); o=Image.new('RGB',(cols*w,r*h))
    for i,(k,im) in enumerate(I): o.paste(im.resize((w,h),Image.LANCZOS),(i%cols*w,i//cols*h)); ImageDraw.Draw(o).text((i%cols*w+3,i//cols*h+3),str(k),fill=(255,0,0))
    o.save(f'work/cap/{name}.png',quality=90)
def run(n,lim=160,keep=35):
    S=[]; page=0; last=None; quiet=0; cl=0; after=0; t0=time.time()
    for k in range(lim):
        im=grab(); a=np.asarray(im.resize((97,56))).astype(int); d=99 if last is None else np.abs(a[34:]-last[34:]).mean()
        if d>2.5 and 6<np.asarray(im).mean()<245: S.append((k,im.copy())); last=a
        b=box(im)
        quiet=quiet+1 if b<60 or d<=.8 else 0
        if len(S)==keep: sheet(S,f'st{n}_{page}'); page+=1; S=[]
        if quiet>=int(__import__("os").environ.get("QT",0) or (22 if n>500 or n in(104,305,404) else 9)) and cl<6: mem.Mem().w(0x80002ff0,(1).to_bytes(4,'big')); cl+=1; quiet=0; print('클리어 치트',k,flush=True)
        emu.cmd(['press '+('options' if k%4==3 else 'triangle')+' 0.08','wait 1.0'])
        if cl and not after: after=k
        if after and k>after+11: break
    if S: sheet(S,f'st{n}_{page}'); page+=1
    print(n,'장',page,'초',round(time.time()-t0))
if __name__=='__main__':
    import boot
    ISO='SD Gundam - GGeneration World (Korean).iso'
    for n in map(int,sys.argv[1:]):
        try:
            import bt
            for _ in range(4):
                jump.arm(n); m=bt.go(ISO); play.run('j',(['r','w2'] if m else [])+['w1','s'])
                if jump.go(n): run(n); break
                print('이동 다시',n,flush=True)
        except BaseException as e: print(n,'실패',repr(e),flush=True)
    emu.stop()
