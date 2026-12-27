"""눈금 확대도: ruler.py 결과접두 배율 이름#번호 …"""
import sys; sys.path.insert(0,'tools/py'); import txd,sheet
from boxes import load
from PIL import Image,ImageDraw,ImageFont
F=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',10)
def rule(im,k):
    w,h=im.size; o=Image.new('RGB',(w*k+22,h*k+14),(0,0,0)); o.paste(im.resize((w*k,h*k),Image.LANCZOS),(22,14)); d=ImageDraw.Draw(o)
    for x in range(0,w,8):
        if x%16==0: d.text((22+x*k-4,1),str(x),font=F,fill=(255,255,0)); d.line((22+x*k,14,22+x*k,14+h*k),fill=(120,60,120))
    for y in range(0,h,8):
        d.text((2,14+y*k-5),str(y),font=F,fill=(255,255,0)); d.line((22,14+y*k,22+w*k,14+y*k),fill=(120,60,120) if y%16==0 else (85,60,95))
    return o
def run(out,k,names,W=1600,H=1600):
    it=[]
    for n in names:
        r,i=n.split('#'); p,b=load(r); it.append((n,rule(sheet.comp(txd.decode(b,txd.ents(b)[int(i)])),k)))
    return sheet.sheets(it,out,W,H,W)
if __name__=='__main__': print(run(sys.argv[1],int(sys.argv[2]),sys.argv[3:]))
