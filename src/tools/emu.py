"""돌핀 배경 조작 도구: start <iso|dol|json> / cmd "press cross" "wait 1" / shot <png> / stop"""
import sys, os, socket, subprocess, time, ctypes
from ctypes import wintypes
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INST=os.environ.get('GINST',''); PORT=26973+10*int(INST or 0); DDIR=os.path.join(ROOT,'tools','Dolphin'+INST)   # GINST=2: 두 번째 에뮬
DOL=os.path.join(DDIR,'Dolphin.exe'); PIDF=os.path.join(ROOT,'work',f'emu{INST}.pid')
user32=ctypes.windll.user32; gdi32=ctypes.windll.gdi32
def cmd(lines):
    s=socket.create_connection(('127.0.0.1',PORT)); f=s.makefile('rw')
    for l in lines: f.write(l+'\n'); f.flush(); f.readline()
    s.close()
def wins():
    pid0=int(open(PIDF).read()); res=[]
    @ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    def cb(h,l):
        p=wintypes.DWORD(); user32.GetWindowThreadProcessId(h,ctypes.byref(p))
        if p.value==pid0 and user32.IsWindowVisible(h):
            n=ctypes.create_unicode_buffer(256); user32.GetWindowTextW(h,n,256); r=wintypes.RECT(); user32.GetClientRect(h,ctypes.byref(r)); res.append((h,n.value,r.right,r.bottom))
        return True
    user32.EnumWindows(cb,0); return res
def grab():
    from PIL import Image
    c=sorted(wins(),key=lambda w:-(w[2]*w[3])); h,t,w,g=c[0]
    hdc=user32.GetDC(h); m=gdi32.CreateCompatibleDC(hdc); bmp=gdi32.CreateCompatibleBitmap(hdc,w,g); gdi32.SelectObject(m,bmp); user32.PrintWindow(h,m,3)
    import struct; bmi=ctypes.create_string_buffer(struct.pack('<IiiHHIIiiII',40,w,-g,1,32,0,0,0,0,0,0)); buf=ctypes.create_string_buffer(w*g*4)
    gdi32.GetDIBits(m,bmp,0,g,buf,bmi,0); im=Image.frombuffer('RGBA',(w,g),buf,'raw','BGRA',0,1).convert('RGB')
    gdi32.DeleteObject(bmp); gdi32.DeleteDC(m); user32.ReleaseDC(h,hdc); return im,t
SS=os.path.join(DDIR,'User','ScreenShots')
def shot(p,sc=1.0):
    """가상 패드 L3 = 돌핀 스크린샷. 새 파일을 p 로 옮긴다."""
    import glob
    from PIL import Image
    ls=lambda:set(glob.glob(os.path.join(SS,"**","*.png"),recursive=True)); a=ls(); cmd(["press l3 0.2"])
    for _ in range(200):
        n=ls()-a
        if n:
            q=n.pop()
            try: im=Image.open(q).convert('RGB'); im.load(); break
            except Exception: pass
        time.sleep(.1); _%70==69 and cmd(["press l3 0.2"])
    else: raise SystemExit('캡처 실패')
    if im.width>900: im=im.resize((854,480))
    im.save(p); os.remove(q); print(p,im.size)
def start(iso):
    subprocess.Popen([sys.executable,os.path.join(os.path.dirname(os.path.abspath(__file__)),'dsu.py')],creationflags=0x08000000)
    time.sleep(.5); si=subprocess.STARTUPINFO(); si.dwFlags=1; si.wShowWindow=4
    p=subprocess.Popen([DOL,'-b','-e',os.path.abspath(iso)],startupinfo=si); open(PIDF,'w').write(str(p.pid)); print('pid',p.pid)
def stop():
    try: cmd(['quit'])
    except Exception: pass
    if os.path.exists(PIDF):
        subprocess.run(['taskkill','/PID',open(PIDF).read(),'/F'],capture_output=True); os.remove(PIDF)
if __name__=='__main__':
    a=sys.argv[1]
    {'start':lambda:start(sys.argv[2]),'cmd':lambda:cmd(sys.argv[2:]),'shot':lambda:shot(sys.argv[2]),'stop':stop,'wins':lambda:print(wins())}[a]()
