"""원본 ISO 데이터 파티션 보기.
  fs.py ls             : 파일 목록을 work/fst.json 으로 저장하고 폴더·확장자별 요약
  fs.py x 정규식…      : 맞는 파일을 work/x/ 로 꺼낸다(디스크 순서대로, 이미 있으면 건너뜀)
  fs.py dol            : work/orig/main.dol"""
import sys, os, re, json, struct, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wbuild, inject
W = inject.W

def tree(S):
    boot = S.read(0, 0x440); fo, fs = [struct.unpack('>I', boot[a:a+4])[0] << 2 for a in (0x424, 0x428)]
    fst = S.read(fo, fs); r = {}
    for p, i in inject.fst_entries(fst).items():
        o, s = struct.unpack('>II', fst[i*12+4:i*12+12]); r[p] = (o << 2, s)
    return r

def main():
    S = wbuild.Src(W + '/original.iso'); a = sys.argv[1]
    if a == 'dol':
        o = struct.unpack('>I', S.read(0x420, 4))[0] << 2; h = S.read(o, 0x100)
        n = max(struct.unpack_from('>I', h, i*4)[0] + struct.unpack_from('>I', h, 0x90+i*4)[0] for i in range(18))
        os.makedirs(W + '/orig', exist_ok=True); open(W + '/orig/main.dol', 'wb').write(S.read(o, n)); print('dol', hex(n)); return
    T = tree(S)
    if a == 'ls':
        json.dump(T, open(W + '/fst.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        D = collections.defaultdict(lambda: [0, 0])
        for p, (o, s) in T.items():
            k = '/'.join(p.split('/')[:-1][:3]) + '/*' + os.path.splitext(p)[1].lower(); D[k][0] += 1; D[k][1] += s
        print('파일', len(T), sum(s for _, s in T.values()) >> 20, 'MB'); print(S.read(0, 6))
        for k, v in sorted(D.items()): print(f'{v[0]:6d} {v[1]/1048576:9.2f}MB {k}')
    if a == 'x':
        n = 0
        for p, (o, s) in sorted(T.items(), key=lambda t: t[1][0]):
            if any(re.search(r, p) for r in sys.argv[2:]):
                q = W + '/x/' + p
                if os.path.exists(q) and os.path.getsize(q) == s: continue
                os.makedirs(os.path.dirname(q), exist_ok=True); open(q, 'wb').write(S.read(o, s)); n += 1
        print('꺼냄', n)
main()
