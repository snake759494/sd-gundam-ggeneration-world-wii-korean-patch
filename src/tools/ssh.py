"""SSHT 컨테이너: 'SSHT',0x1000,재배치표 위치(-1이면 별도 파일) + 자료. 재배치표='SSHF',개수,위치들"""
import struct,re,os
def load(p):
    b=open(p,'rb').read(); r=struct.unpack_from('>I',b,8)[0]
    if r!=0xffffffff and b[r:r+4]==b'SSHF': f=b[r:]; body=b[:r]
    else:
        q=None
        for e in('.ofs','.offset'):
            if os.path.exists(os.path.splitext(p)[0]+e): q=os.path.splitext(p)[0]+e
        f=open(q,'rb').read(); body=b
    n=struct.unpack_from('>I',f,4)[0]; return b,body,list(struct.unpack_from('>%dI'%n,f,8))
