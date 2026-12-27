"""정상 전투로 이기기(확인용): 점수가 있는 유닛(적)은 HP 1, 나머지는 HP 30000으로 두고 2버튼으로 턴 넘김·반격. 멈추면 1버튼+왼쪽 이동으로 빠져나옴
사용: win.py 이름 걸음수 -> work/cap/이름_*.png (바뀐 화면)"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import mem,struct,emu,numpy as np
from auto import grab,sheet,box
HOOK=None; PICK=None
def cheat(m):
    e=0
    for a in m.find(0x803c2f20):
        s,h=struct.unpack('>II',m.r(a+0x1c,8)); v=(0 if os.path.exists('work/zero') else 1) if s else 99999; e+=bool(s and h)
        if h and h!=v: m.w(a+0x20,v.to_bytes(4,'big'))
        if h and not s: m.w(a+0x24,(900).to_bytes(2,'big'))                          # 아군 EN
    return e
def alive(m):
    P=[(struct.unpack('>I',m.r(a+4,4))[0],struct.unpack('>I',m.r(a+0x1c,4))[0]) for a in m.find(0x803c2f20)]
    return sum(1 for p,s in P if p and s)
def run(name,n,keep=48,talk=False,until=0):
    m=mem.Mem(); S=[]; page=0; H=[]; last=None; st=0; mv='up'; quiet=0; Q=None; sortie=0
    for k in range(n):
        if os.path.exists('work/stop'): break
        if k%2==0: cheat(m)
        if until and sortie and k%3==0 and alive(m)<=until: print('남은 적',alive(m)); break
        im=grab(); a=np.asarray(im.resize((97,56))).astype(int); d=99 if last is None else np.abs(a-last).mean()
        if (d>4 or talk and d>1.2) and not (len(H)>2 and ((np.abs(a[8:50]-H[-2]).max(2)>30).mean()<.06)) and np.asarray(im).mean()>6 and (not talk or box(im)>150): S.append((k,im.copy())); last=a
        if len(S)==keep: sheet(S,f'{name}_{page}',6,.33); page+=1; S=[]
        A=np.asarray(im.resize((778,448))).astype(int); r,g,b=A[30:66,2:14].reshape(-1,3).mean(0)
        if r<45 and g>75 and b>90 and b-r>70:                                     # 「아군 출격 중」: 2로 배치, +로 시작
            sortie+=1; H=[]; quiet=0; emu.cmd(['press '+('options' if sortie%5==0 else 'triangle')+' 0.08','wait 1.2']); continue
        H=(H+[a[8:50]])[-7:]; ch=lambda x,y:(np.abs(x-y).max(2)>30).mean()
        b=np.asarray(im.resize((778,448)).crop((10,422,200,444))).min(2)>200       # 맨 아래 안내 글이 그대로인 횟수
        quiet=quiet+1 if Q is not None and b.sum()>80 and (b^Q).sum()<.3*b.sum() else 0; Q=b
        if sortie and (len(H)==7 and max(ch(H[q],H[q+2]) for q in range(5))<.06 or quiet>=5):
            quiet=0
            st+=1; mv=['up','left','down','right'][st//3%4]
            emu.cmd(['press square 0.1','wait 0.9']+[f'press {mv} 0.1','wait 0.4']*3); H=[]
        Y=A[150:185,525:560].reshape(-1,3).mean(0)
        if PICK and Y[0]>215 and Y[1]>190 and Y[2]<110: PICK(); H=[]; continue
        G=A[205:330,380:460].reshape(-1,3); off=((G[:,1]>G[:,0]+40)&(G[:,1]>G[:,2]+15)).mean()>.35      # 전투 연출 물음 → B(끔)
        if off and HOOK: HOOK(); H=[]; quiet=0; continue
        emu.cmd(['press '+('circle' if off else 'triangle')+' 0.08','wait 0.85'])
    if S: sheet(S,f'{name}_{page}',6,.33); page+=1
    print(name,'장',page,'멈춤',st)
if __name__=='__main__': run(sys.argv[1],int(sys.argv[2]),talk=len(sys.argv)>3)
