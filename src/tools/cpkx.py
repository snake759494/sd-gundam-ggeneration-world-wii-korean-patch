"""CPK 안 파일 꺼내기: cpkx.py 정규식…  -> work/x/data/... (디스크 순서, 있으면 건너뜀)"""
import sys,os,re,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import wbuild; W=wbuild.W
def main():
    S=wbuild.Src(W+'/original.iso'); T=json.load(open(W+'/fst.json',encoding='utf-8')); n=b=0
    for c in ('DATA00','DATA01'):
        base=T[f'cpk/{c}.cpk'][0]
        for p,a,z,x,i in sorted(json.load(open(f'{W}/cpk_{c}.json',encoding='utf-8')),key=lambda r:r[1]):
            if not any(re.search(r,p) for r in sys.argv[1:]): continue
            q=f'{W}/x/{p}'
            if os.path.exists(q) and os.path.getsize(q)==z: continue
            os.makedirs(os.path.dirname(q),exist_ok=True); open(q,'wb').write(S.read(base+a,z)); n+=1; b+=z
    print('꺼냄',n,b>>10,'KB')
if __name__=='__main__': main()
