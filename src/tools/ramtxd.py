"""실행 중인 게임 메모리에 올라온 TXD 목록과 그림 모아보기: ramtxd.py 결과접두 [최대폭]"""
import sys,struct; sys.path.insert(0,'tools/py'); import txd,sheet,mem
def items():
    M=mem.Mem()
    for b,n in((0x80000000,0x1800000),(0x90000000,0x4000000)):
        m=M.r(b,n); i=m.find(b'\0TXD')
        while i>=0:
            s=m[i-12:]
            if s[:4]==b'SSHT':
                a=b+i-12; f=lambda v:v-a if v>=0x80000000 else v; E=[]
                p,n=struct.unpack_from('>2I',s,20); p=f(p)
                for k in range(min(n,400)):
                    try:
                        q=list(struct.unpack_from('>I6HI4I',s,p+32*k)); z=f(q[0]); nm=s[z:z+60].split(b'\0')[0].decode('cp932','replace'); q=[k,nm]+q[1:6]+[q[7]]+[f(v) for v in q[8:]]; E.append(tuple(q))
                    except Exception: break
                yield a,s,E
            i=m.find(b'\0TXD',i+4)
if __name__=='__main__':
    I=[]
    for a,s,E in items():
        print(hex(a),len(E),[e[1] for e in E][:30])
        for t in E:
            try: I.append((f'{a&0xfffffff:x}#{t[0]}',sheet.comp(txd.decode(s,t))))
            except Exception: pass
    print(sheet.sheets(I,sys.argv[1],1500,1500,300))
