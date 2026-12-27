"""게임 zip 다시 묶기: 바꾼 항목만 새로 압축하고 나머지는 원본 바이트 그대로"""
import struct,zlib
def read(b):
    e=b.rindex(b'PK\5\6'); n,cs,co=struct.unpack_from('<HII',b,e+10); p=co; r=[]
    for _ in range(n):
        h=list(struct.unpack_from('<IHHHHHHIIIHHHHHII',b,p)); nl,xl,cl=h[10:13]; nm=b[p+46:p+46+nl]; tail=b[p+46+nl:p+46+nl+xl+cl]
        o=h[16]; lh=list(struct.unpack_from('<IHHHHHIIIHH',b,o)); s=o+30+lh[9]+lh[10]; r.append([h,nm,tail,lh,b[o+30:s],b[s:s+h[8]]]); p+=46+nl+xl+cl
    return r,b[e:]
def get(x): return x[5] if x[0][4]==0 else zlib.decompress(x[5],-15)
def write(R,eocd,new):
    """new: {항목 이름 바이트: 자료}"""
    o=bytearray(); c=bytearray(); left=set(new)
    for h,nm,tail,lh,ex,d in R:
        h=h[:]; lh=lh[:]
        if nm in new:
            u=new[nm]; left.discard(nm); z=zlib.compressobj(9,8,-15); d=z.compress(u)+z.flush() if h[4]==8 else u
            h[7:10]=[zlib.crc32(u),len(d),len(u)]; lh[6:9]=h[7:10]; h[3]&=~8; lh[2]&=~8
        h[16]=len(o); o+=struct.pack('<IHHHHHIIIHH',*lh)+ex+d; c+=struct.pack('<IHHHHHHIIIHHHHHII',*h)+nm+tail
    assert not left,left
    e=bytearray(eocd); struct.pack_into('<II',e,12,len(c),len(o)); return bytes(o+c+e)
if __name__=='__main__':
    import zipfile,io,glob
    for p in glob.glob('work/x/data/layout/*.zip')[:12]:
        b=open(p,'rb').read(); R,e=read(b); w=write(R,e,{}); w2=write(R,e,{R[0][1]:get(R[0])}); assert zipfile.ZipFile(io.BytesIO(w2)).testzip() is None; print(p[-14:],len(b),len(w),w==b,len(w2))
