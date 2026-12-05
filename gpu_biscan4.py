import torch,numpy as np,itertools,time,pickle
dev='cuda'
exec(open('/tmp/geosearch_repo/gpu_biscan3.py').read().split('slots=[]')[0])
slots=[]
for v in 'ABCD':
    for o in 'ABCD':
        if o!=v:slots.append((v,o))
ceq=list(itertools.combinations(range(len(slots)),2))
cpairs=list(itertools.combinations(range(len(ceq)),2))
torch.manual_seed(0)
P=genbi(1400,0)
print('bicentric scan v4: filtered, expanded conclusions',flush=True)
t0=time.time()
found=[]
def diag_intersect(P):
    A,B,C,D=P[:,0],P[:,1],P[:,2],P[:,3]
    d1=C-A;d2=D-B
    M=torch.stack([torch.stack([d1[:,0],-d2[:,0]],-1),torch.stack([d1[:,1],-d2[:,1]],-1)],1)
    rhs=B-A
    try: ts=torch.linalg.solve(M,rhs.unsqueeze(-1)).squeeze(-1)
    except: return None
    return A+ts[:,0:1]*d1
PI=diag_intersect(P)
vp=list(itertools.combinations('ABCD',2))
for ci,(i1,i2) in enumerate(cpairs):
    c1=(slots[ceq[i1][0]],slots[ceq[i1][1]])
    c2=(slots[ceq[i2][0]],slots[ceq[i2][1]])
    # AUTO-KILL FILTER: skip systems whose constraints hold at diagonal intersection (inscribed-angle degeneracy)
    r1=torch.abs(slotval(PI,V:={'A':P[:,0],'B':P[:,1],'C':P[:,2],'D':P[:,3]},c1[0])-slotval(PI,V,c1[1]))
    V={'A':P[:,0],'B':P[:,1],'C':P[:,2],'D':P[:,3]}
    r1=torch.abs(slotval(PI,V,c1[0])-slotval(PI,V,c1[1]))
    r2=torch.abs(slotval(PI,V,c2[0])-slotval(PI,V,c2[1]))
    frac_diag=((r1<3e-3)&(r2<3e-3)).float().mean().item()
    if frac_diag>0.7: continue
    X,conv,V=solve_X2(P,c1,c2)
    cf=conv.float().mean().item()
    if cf<0.3:continue
    strong=[]
    # angle equality conclusions at X
    for (a,b),(c,d) in itertools.combinations(vp,2):
        if set(a+b)&set(c+d):continue
        dd=torch.abs(angat(V[a],X,V[b])-angat(V[c],X,V[d]))
        fe=((dd<3e-3)&conv).float().sum().item()/max(conv.float().sum().item(),1)
        if fe>0.7:strong.append(('EQ'+a+b,c+d,round(fe,2)))
    # supplementary conclusions
    for (a,b),(c,d) in itertools.combinations(vp,2):
        if set(a+b)&set(c+d):continue
        s=angat(V[a],X,V[b])+angat(V[c],X,V[d])
        fh=(torch.abs(s-np.pi)<3e-3)&conv
        fr=fh.float().sum().item()/max(conv.float().sum().item(),1)
        if fr>0.7:strong.append(('SUP'+a+b,c+d,round(fr,2)))
    # metric/power conclusions: XA*XC=XB*XD, XA=XB etc, ratios XA/XB=XC/XD
    dA=torch.sqrt(((X-V['A'])**2).sum(-1));dB=torch.sqrt(((X-V['B'])**2).sum(-1));dC=torch.sqrt(((X-V['C'])**2).sum(-1));dD=torch.sqrt(((X-V['D'])**2).sum(-1))
    pow1=torch.abs(dA*dC-dB*dD)/(dA*dC+1e-9)
    fp1=((pow1<3e-3)&conv).float().sum().item()/max(conv.float().sum().item(),1)
    if fp1>0.7:strong.append(('POW AC=BD',round(fp1,2)))
    r_abcd=torch.abs(dA/dB-dC/dD)
    fr2=((r_abcd<3e-3)&conv).float().sum().item()/max(conv.float().sum().item(),1)
    if fr2>0.7:strong.append(('RATIO AB=CD',round(fr2,2)))
    r_ba=torch.abs(dA/dC-dB/dD)
    fr3=((r_ba<3e-3)&conv).float().sum().item()/max(conv.float().sum().item(),1)
    if fr3>0.7:strong.append(('RATIO AC=BD',round(fr3,2)))
    if strong:
        print('HIT',c1,c2,strong,'conv %.2f'%cf,flush=True)
        found.append((c1,c2,strong))
    if time.time()-t0>2700:print('timeout at',ci,flush=True);break
pickle.dump(found,open('/tmp/biscan4.pkl','wb'))
print('done time',time.time()-t0,'found',len(found),flush=True)
