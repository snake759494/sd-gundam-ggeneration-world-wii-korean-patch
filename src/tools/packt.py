"""이벤트 대사(t)·조건문(c)·전투 대사(b)·설명(u)·도감(p) 묶음. 코드 간단화 규칙은 simp()/back()"""
import sys,os,re,glob,json,struct,collections; sys.path.insert(0,'tools/py'); import ssh,ext
from pack import d,name,sq,T,tm
def simp(s,nl='$n'):
    """$s20 제거, $s100………$s20 -> ……, $n -> \\n, $e -> |"""
    s=s.replace('\t','')
    s=re.sub(r'\$s100…+\$s20',"……",s); s=s.replace('$s20',''); s=re.sub(r'(\$n)+$','',s) if nl=='$n' else s.rstrip('\n')
    s=s.replace('$n$e','|').replace('$e','|'); return s.replace(nl,'\\n').replace('\n','\\n')
def back(j,k,nl='$n'):
    """번역 k 를 원문 j 의 코드 형식으로"""
    k=k.replace('…','……') if False else k
    r=re.sub(r'…+','$s100…$s20',k) if '$s100' in j else k
    r=r.replace('$s100…$s20','$s100……$s20'); r=re.sub(r'(\$s20)?\|',lambda m:(m[1] or '')+('$n$e' if nl=='$n' else '$e'),r)
    r=r.replace('\\n',nl); 
    if j.startswith('$s20'): r='$s20'+r
    if nl=='$n' and j.endswith('$n'): r+='$n'
    if nl=='\n' and j.endswith('\n'): r+='\n'
    return r
def speakers(p):
    b,body,R=ssh.load(p); h=struct.unpack_from('>17I',b,16); so,sn=h[2],h[10]
    nm=lambda o:body[so+o:body.index(b'\0',so+o)].decode('cp932','replace')
    vt=None   # 전역 변수표: 이름,플래그,형식,값,0,번호<<16
    for o in range(h[1],so-48,4):
        w=struct.unpack_from('>12I',body,o)
        if w[5]==0 and w[11]==0x10000 and w[0]<sn and w[6]<sn and nm(w[0])[:12]=='ActiveWindow': vt=o; break
    V={}
    if vt:
        i=0
        while struct.unpack_from('>I',body,vt+24*i+20)[0]==i<<16: V[i]=nm(struct.unpack_from('>I',body,vt+24*i)[0]); i+=1
    r={}; ops=re.compile(rb'(?:\x08(..)|\x06(....))(?:\x08\x00[\x04-\x0c]|\x04\x00[\x00-\x0c])(?:\x08\x00[\x04-\x0c]|\x04\x00[\x00-\x0c]|\x0d\x00\x82)?\x0d\x00[\x00-\x06]\x0a(?:\x06....(?:\x08\x00.)?)?$',re.S)
    for i,s,H in ext.essb(p):
        S=[]
        for x in H:
            for k in range(26,8,-1):
                m=ops.match(bytes(body[x-1-k:x-1]))
                if not m: continue
                w=V.get(int.from_bytes(m[1],'big'),'') if m[1] else (nm(int.from_bytes(m[2],'big')) if int.from_bytes(m[2],'big')<sn else '')
                w=w.replace('Cid','')
                if m[1] and not V.get(int.from_bytes(m[1],'big'),'').startswith('Cid'): continue
                if w and w not in S and len(w)<20: S.append(w)
                if w: break
        r[i]=('/'.join(S) or '?',s)
    return r
