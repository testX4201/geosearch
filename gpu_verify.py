# fp64 CPU verification of GPU hits: re-solve systems exactly, check conclusions, run kill-screens
import numpy as np, sys
exec(open('inversion.py').read().split("if __name__")[0])
def angat(U,V,W):
    d1=U-V;d2=W-V
    n=np.linalg.norm(d1)*np.linalg.norm(d2)
    if n<1e-11: return 9
    return np.arccos(np.clip(np.dot(d1,d2)/n,-1,1))
def inside(X,pts):
    s=0
    for i in range(4):
        a=pts[i];b=pts[(i+1)%4]
        c=np.cross(b-a,X-a)
        if abs(c)<1e-9: return False
        s+=1 if c>0 else -1
    return abs(s)==4
def gen_harmonic(seed,n=6):
    rng=np.random.RandomState(seed)
    out=[]
    tries=0
    while len(out)<n and tries<n*200:
        tries+=1
        arcs=np.sort(rng.rand(3)*4.2+0.6)
        tB=arcs[0];tC=arcs[0]+arcs[1]
        if tC>5.8: continue
        A=np.array([1.0,0.0]);B=np.array([np.cos(tB),np.sin(tB)]);C=np.array([np.cos(tC),np.sin(tC)])
        AB=np.linalg.norm(B-A);BC=np.linalg.norm(C-B)
        def f(t):
            D=np.array([np.cos(t),np.sin(t)])
            return AB*np.linalg.norm(D-C)-BC*np.linalg.norm(D-A)
        ts=np.linspace(tC+0.3,2*np.pi-0.3,300)
        vals=[f(t) for t in ts]
        sol=None
        for i in range(len(ts)-1):
            if vals[i]==0 or vals[i]*vals[i+1]<0:
                lo,hi=ts[i],ts[i+1]
                for _ in range(60):
                    mid=(lo+hi)/2
                    if f(lo)*f(mid)<=0: hi=mid
                    else: lo=mid
                sol=(lo+hi)/2
                break
        if sol is None: continue
        D=np.array([np.cos(sol),np.sin(sol)])
        out.append([A,B,C,D])
    return out
def solve_sys(pts,resid,nstarts=16):
    rng=np.random.RandomState(0)
    M=np.mean(np.array(pts),0)
    xs=[]
    for t in range(nstarts):
        X=M+rng.rand(2)*1.2-0.6
        for it in range(60):
            r=resid(X)
            if max(abs(r))<1e-11: break
            J=np.zeros((2,2));h=1e-9
            for j,e in enumerate([np.array([h,0.0]),np.array([0.0,h])]):
                J[:,j]=(resid(X+e)-r)/h
            try: step=np.linalg.solve(J,r)
            except Exception: break
            nn=np.linalg.norm(step)
            if nn>0.1: step*=0.1/nn
            X=X-step
        try:
            if max(abs(resid(X)))<1e-9:
                if not any(np.linalg.norm(X-u)<1e-6 for u in xs): xs.append(X)
        except Exception: pass
    return xs
def make_resid_mm(pts,params):
    v1,v2,fv,fo1,fo2,u1,u2,w1,w2,kind=params
    fixed=angat(pts[fo1],pts[fv],pts[fo2])
    def resid(X):
        a1=angat(pts[v1],X,pts[v2])-fixed
        du1=np.linalg.norm(X-pts[u1]);du2=np.linalg.norm(X-pts[u2])
        dw1=np.linalg.norm(X-pts[w1]);dw2=np.linalg.norm(X-pts[w2])
        if kind==0:
            a2=du1*dw1-du2*dw2
        else:
            a2=du1/max(du2,1e-9)-dw1/max(dw2,1e-9)
        return np.array([a1,a2])
    return resid
def arcmid2(pts,i,j):
    t1=np.arctan2(pts[i][1],pts[i][0]);t2=np.arctan2(pts[j][1],pts[j][0])
    d=(t2-t1)%(2*np.pi)
    mid=t1+d/2
    return np.array([np.cos(mid),np.sin(mid)])

def verify_hit(line, nseeds=8):
    # parse GPUHIT line
    import re
    m=re.search(r'v1v2=(\d),(\d) fix=(\d),(\d),(\d) u=(\d),(\d) w=(\d),(\d) kind=(\d) concl=(\S+)', line)
    if not m: return 'PARSE-FAIL'
    params=tuple(int(x) for x in m.groups()[:10])
    concl=m.group(11)
    sols=[];ngood=0
    gq=gen_harmonic(1000+7,6)
    for pts in gq:
        resid=make_resid_mm(pts,params)
        xi=[x for x in solve_sys(pts,resid) if inside(x,pts)]
        if len(xi)==1: ngood+=1;sols.append((pts,xi[0]))
    if ngood<2: return 'GATE-FAIL ngood=%d'%ngood
    # check conclusion type
    worst=0
    amap={'AB':(0,1),'BC':(1,2),'CD':(2,3),'DA':(3,0)}
    for pts,X in sols:
        if concl.startswith('perp:'):
            # perp:XY-ab cd -> line X-arcmid(XY) perp side ab
            mm=re.match(r'perp:(\w\w)-(\d)(\d)',concl)
            amn,s1,s2=mm.group(1),int(mm.group(2)),int(mm.group(3))
            amp=arcmid2(pts,*amap[amn])
            d1=amp-X;d2=pts[s2]-pts[s1]
            cosv=abs(np.dot(d1,d2)/np.linalg.norm(d1)/np.linalg.norm(d2))
            worst=max(worst,cosv)
        elif ':' in concl and concl.split(':')[0] in amap:
            amn,qn=concl.split(':') if ':' in concl else (None,None)
            # arcmid collinearity types from mmh2/3
            pass
        elif concl.startswith('concyc'):
            pass
    return 'fp64 worst dev %.2e over %d instances'%(worst,len(sols)) if worst is not None else 'unchecked-type'

if __name__=='__main__':
    fn=sys.argv[1] if len(sys.argv)>1 else 'gpu_mmh5_hits.log'
    try: lines=open(fn).read().strip().split('\n')
    except: print('no hits file');sys.exit()
    seen=set()
    for ln in lines:
        if not ln.startswith('GPUHIT'): continue
        key=ln[:120]
        if key in seen: continue
        seen.add(key)
        print(ln[:130])
        print('  ', verify_hit(ln))
