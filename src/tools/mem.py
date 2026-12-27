"""돌핀(내가 켠 프로세스) 메모리 읽기/쓰기. MEM1 0x80000000, MEM2 0x90000000"""
import ctypes,sys,os,struct,numpy as np; from ctypes import wintypes as w
k=ctypes.WinDLL('kernel32',use_last_error=True); R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
class MBI(ctypes.Structure): _fields_=[('b',ctypes.c_ulonglong),('ab',ctypes.c_ulonglong),('ap',w.DWORD),('pa',w.DWORD),('rs',ctypes.c_ulonglong),('st',w.DWORD),('pr',w.DWORD),('ty',w.DWORD),('pb',w.DWORD)]
class Mem:
    def __init__(s):
        s.h=k.OpenProcess(0x438,False,int(open(R+'/work/emu'+os.environ.get('GINST','')+'.pid').read())); k.VirtualQueryEx.argtypes=[w.HANDLE,ctypes.c_ulonglong,ctypes.c_void_p,ctypes.c_size_t]; a=0; m=MBI(); s.m1=s.m2=None
        while k.VirtualQueryEx(s.h,a,ctypes.byref(m),ctypes.sizeof(m)):
            if m.ty==0x40000 and m.st==0x1000:
                if m.rs==0x2000000 and s.m1 is None and s._r(m.b,6)==b'SDJJAF': s.m1=m.b
                if m.rs==0x4000000 and s.m2 is None: s.m2=m.b
            a=m.b+m.rs
        assert s.m1 and s.m2,(s.m1,s.m2)
    def _r(s,a,n): b=ctypes.create_string_buffer(n); g=ctypes.c_size_t(); k.ReadProcessMemory(s.h,ctypes.c_ulonglong(a),b,n,ctypes.byref(g)); return b.raw[:g.value]
    def at(s,a): return s.m1+a-0x80000000 if a<0x90000000 else s.m2+a-0x90000000
    def r(s,a,n): return s._r(s.at(a),n)
    def w(s,a,b): g=ctypes.c_size_t(); assert k.WriteProcessMemory(s.h,ctypes.c_ulonglong(s.at(a)),b,len(b),ctypes.byref(g))
    def find(s,v,fmt='>u4',al=4):
        o=[]
        for b,n in((0x80000000,0x1800000),(0x90000000,0x4000000)):
            x=np.frombuffer(s.r(b,n),fmt); o+=[b+int(i)*x.itemsize for i in np.nonzero(x==v)[0]]
        return o
