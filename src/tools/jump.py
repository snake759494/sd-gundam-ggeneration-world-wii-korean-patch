"""확인용 치트: 새 게임을 고른 뒤 원하는 스테이지로 보냄. jump.py 스테이지번호  (타이틀 메뉴의 NEW GAME 에 커서가 있을 때 실행)"""
import sys,time,struct,threading; sys.path.insert(0,'tools/py'); import mem,emu
A=0x80517cf8
INI=f'tools/Dolphin{emu.INST}/User/GameSettings/SDJJAF.ini'
def arm(n,src=501):
    """켜기 전에: 매 프레임 스테이지 번호가 501 이면 n 으로(0이면 끔)"""
    import re; s=re.sub(r'\n?\[OnFrame.*',"",open(INI).read(),flags=re.S)
    if n and n!=src: s=s.rstrip('\n')+f'\n[OnFrame]\n$jump\n0x{A:08X}:dword:0x{n:08X}:0x{src:08X}\n[OnFrame_Enabled]\n$jump\n'
    open(INI,'w').write(s)
def go(n):
    """같은 일을 밖에서도 감시(둘 중 하나만 맞아도 됨)"""
    M=mem.Mem(); stop=[0]; hit=[0]; v0=struct.pack('>I',501); v1=struct.pack('>I',n)
    def spin():
        while not stop[0]:
            if M.r(A,4)==v0 and n!=501: M.w(A,v1); hit[0]+=1
            time.sleep(0)
    t=threading.Thread(target=spin); t.start(); i=b''
    try:
        emu.cmd(['press triangle 0.1'])
        for _ in range(25):
            time.sleep(1); i=M.r(0x8051ad80,40).split(b'\0')[0]
            if b'stage' in i: break
    finally: stop[0]=1; t.join()
    print('밖에서 바꾼 횟수',hit[0],'읽은 폴더',i,flush=True); return f'/{n}_'.encode() in i
if __name__=='__main__': go(int(sys.argv[1]))
