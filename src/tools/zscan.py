"""CPK 안 zip 전체 훑기 -> work/z.pkl {(crc,크기): [zip안이름, [zip경로…], 자료 또는 None]}"""
import sys,json,io,zipfile,pickle,os; sys.path.insert(0,'tools/py'); import wbuild
S=wbuild.Src('work/original.iso'); F=json.load(open('work/fst.json',encoding='utf8')); D={}; bad=[]
for c in('DATA00','DATA01'):
    base=F[f'cpk/{c}.cpk'][0]; L=sorted((x for x in json.load(open(f'work/cpk_{c}.json',encoding='utf8')) if x[0].endswith('.zip')),key=lambda x:x[1])
    i=0
    while i<len(L):
        j=i
        while j+1<len(L) and L[j+1][1]+L[j+1][2]-L[i][1]<(48<<20) and L[j+1][1]-(L[j][1]+L[j][2])<(1<<20): j+=1
        o=L[i][1]; B=S.read(base+o,L[j][1]+L[j][2]-o)
        for p,a,z,*_ in L[i:j+1]:
            try: Z=zipfile.ZipFile(io.BytesIO(B[a-o:a-o+z]))
            except Exception as e: bad.append((p,str(e))); continue
            for m in Z.infolist():
                k=(m.CRC,m.file_size); e=D.get(k)
                if e is None:
                    keep=m.filename.lower().endswith('.txd') and '/scene/unit/' not in p
                    e=D[k]=[m.filename,[],Z.read(m) if keep else None]
                e[1].append(p)
        i=j+1; print(c,i,len(L),flush=True)
pickle.dump((D,bad),open('work/z.pkl','wb'))
from collections import Counter
C=Counter(); 
for (cr,n),(f,ps,d) in D.items(): C[(os.path.splitext(f)[1],d is not None)]+=1
print(C,len(bad),bad[:3],os.path.getsize('work/z.pkl')>>20,'MB')
