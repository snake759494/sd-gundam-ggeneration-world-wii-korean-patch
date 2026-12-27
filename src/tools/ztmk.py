"""규격에 나오는 zip 안 그림만 추려 work/zt.pkl 을 만든다 (zscan.py, zscan2.py 다음에 한 번)"""
import pickle,sys; sys.path.insert(0,'tools/py'); import imgko
want={n.split('#')[0] for n in imgko.specs()}; out={}
for q in('work/z.pkl','work/z2.pkl'):
    for f,ps,d in pickle.load(open(q,'rb'))[0].values():
        if d is None: continue
        for p in ps:
            if (p[5:] if p.startswith('data/') else p)+':'+f in want: out[p+':'+f]=d
pickle.dump(out,open('work/zt.pkl','wb')); have={k[5:] if k.startswith('data/') else k for k in out}
print(len(out),'없는 것',sorted(x for x in want if ':' in x and x not in have)[:5])
