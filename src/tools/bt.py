"""타이틀 메뉴까지: bt.py [iso]"""
import sys,time; sys.path.insert(0,'tools/py'); import emu,play
def go(iso):
    try: emu.stop()
    except Exception: pass
    emu.start(iso)
    for _ in range(60):
        time.sleep(2)
        if any('SDJJAF' in w[1] for w in emu.wins()): break
    # 타이틀 메뉴(LOAD/NEW GAME 파란 줄)가 보일 때까지 넘김
    import numpy as np,contextlib,io; from PIL import Image
    time.sleep(12)
    for k in range(40):
        with contextlib.redirect_stdout(io.StringIO()): emu.shot(f'work/cap/_b{emu.INST}.png')
        a=np.asarray(Image.open(f'work/cap/_b{emu.INST}.png').convert('RGB')).astype(int); f=lambda y:a[y-6:y+6,60:250].mean((0,1)); R=[f(310),f(372)]
        on=[c[2]>150 and c[2]>c[0]+70 for c in R]
        if any(on) and not all(on): print('메뉴',k,on); return on.index(True)
        emu.cmd(['press '+('options' if k%2 else 'triangle')+' 0.1','wait 2'])
    raise RuntimeError('타이틀 메뉴 못 찾음')
if __name__=='__main__': go(sys.argv[1] if len(sys.argv)>1 else 'SD Gundam - GGeneration World (Korean).iso')
