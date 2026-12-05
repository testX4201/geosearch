exec(open("gpu_cs2.py").read().split("if "+"__name"+"__")[0])
import torch,numpy as np

def orthocenter_t(P1,P2,P3):
    # orthocenter of triangle: altitudes intersection — for points on unit circle centered origin: H = P1+P2+P3 (vector sum!)
    return P1+P2+P3  # exact for unit circle centered at origin

g=torch.Generator(device='cpu').manual_seed(9)
init=torch.rand(2048,3,generator=g)*5.5+0.2
init,_=torch.sort(init,dim=1)
ts=torch.cat([torch.zeros(2048,1),init],dim=1).to(dev)
gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
ts=ts[gaps>0.25]
pts=mkquad_t(ts)
d=objs_t(pts)
A,B,C,D=d['A'],d['B'],d['C'],d['D']
E,F,G,MIQ=d['E'],d['F'],d['G'],d['MIQ']
O=torch.zeros_like(A)
# orthocenters of the 4 triangles
Ha=orthocenter_t(B,C,D)  # opp A
Hb=orthocenter_t(A,C,D)
Hc=orthocenter_t(A,B,D)
Hd=orthocenter_t(A,B,C)
tests={}
# classical: HaHbCcHd congruent to ABCD — check Ha-Hb parallel/equal DC etc
tests['HaHb_eqAB']=(torch.norm(Ha-Hb-(A-B),dim=-1)).abs().median().item()
# incidences: do orthocenter-vertex lines pass through G/E/F?
tests['colHaAG']=coldev_t(Ha,A,G).median().item()
tests['colHaHd_BC']=coldev_t(Ha,Hd,(B+C)/2).median().item()
# orthocenter of diagonal triangle EFG? = O classical (Brokard)
Ho=orthocenter_t(E,F,G)  # invalid formula (not on unit circle) skip
# line intersections: HaHb meets HcHd at?
X=lineX_t(Ha,Hb,Hc,Hd)
tests['XeqG']=(torch.norm(X-G,dim=-1)).median().item()
tests['XeqO']=(torch.norm(X-O,dim=-1)).median().item()
tests['Xoncirc']=(torch.norm(X,dim=-1)-1).abs().median().item()
# Ha+Hb relation to vertices: since Ha=B+C+D, Hb=A+C+D => Ha-Hb=B-A — trivially parallel equal — classical trivial
# deeper: intersection of AH_a type lines (Simson-ish)
# perpendicularity: is GH perpendicular anything
tests['colHaHbG']=coldev_t(Ha,Hb,G).median().item()
tests['colHaHbN2']=coldev_t(Ha,Hb,d['N2']).median().item()
# anticenter-like: does line HaA pass through anticenter of quad
tests['HaA_midpoint_on?']=0.0
for k,v in tests.items():
    if v: print(k,'%.2e'%v)
# orthocenter concyc: Ha,Hb,Hc concyclic with anything — they form congruent circle trivially
# do lines AHa,BHb,CHc,DHd concur? — trivially at? hmm — A+Ha = A+B+C+D same for all! midpoint of AHa = (A+B+C+D)/2 for all four!
S=(A+B+C+D)/2
tests2={
 'midAHa_all_equal':max((torch.norm((A+Ha)/2-S,dim=-1)).median().item(),(torch.norm((B+Hb)/2-S,dim=-1)).median().item()),
}
print('midpoints of AHa etc all coincide at S=(A+B+C+D)/2 — med','%.2e'%tests2['midAHa_all_equal'],'(classical anticenter triviality)')
