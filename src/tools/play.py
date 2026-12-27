"""여러 조작과 캡처를 한 번에: play.py 이름 동작… (동작: a/b/1/2/+/-/u/d/l/r[*횟수], w초, s=캡처, ff=배속 전환) -> work/cap/이름.png 한 장으로 모음"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import emu
from PIL import Image,ImageDraw
K={'a':'cross','b':'circle','1':'square','2':'triangle','+':'options','-':'share','u':'up','d':'down','l':'left','r':'right','ff':'r3','c':'l1','z':'r1'}
def run(name,acts,cols=3,sc=.62):
    os.makedirs('work/cap',exist_ok=True); I=[]
    for x in acts:
        k,_,n=x.partition('*'); n=int(n or 1)
        if k=='s': emu.shot(f'work/cap/_t{emu.INST}.png'); I.append(Image.open(f'work/cap/_t{emu.INST}.png').convert('RGB'))
        elif k[0]=='w' and len(k)>1: emu.cmd([f'wait {k[1:]}'])
        else:
            for _ in range(n): emu.cmd([f'press {K.get(k,k)} 0.1','wait 0.15'])
    if I:
        w,h=int(I[0].width*sc),int(I[0].height*sc); c=min(cols,len(I)); r=-(-len(I)//c); o=Image.new('RGB',(c*w,r*h))
        for i,im in enumerate(I): o.paste(im.resize((w,h),Image.LANCZOS),(i%c*w,i//c*h)); ImageDraw.Draw(o).text((i%c*w+3,i//c*h+3),str(i),fill=(255,0,0))
        o.save(f'work/cap/{name}.png'); print(name,o.size)
if __name__=='__main__': run(sys.argv[1],sys.argv[2:])
