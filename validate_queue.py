"""Continuously triage miner-log families: exactness plus one-condition necessity."""
import sys,ast,re,glob,time,os,warnings
warnings.filterwarnings('ignore')
sys.path.insert(0,'/home/ubuntu/repos/geosearch')
import numpy as np
from gpuvalidate import solve_family
from poly_triager import target_res
import gpu_miner

def parse_conds(txt):
    txt=re.sub(r"np\.str_\('([^']+)'\)",r"'\1'",txt)
    return ast.literal_eval(txt)

def parse_logs(files):
    fams={}
    for fn in files:
        lines=open(fn,errors='ignore').read().splitlines()
        for i,line in enumerate(lines):
            if ' CONDS ' not in line:continue
            m=re.search(r'VHITS (\d+) AHITS (\d+) OHITS (\d+)',line)
            if not m:continue
            v,a,o=map(int,m.groups())
            if o+v+a>25 or o+v+a==0:continue
            try:
                conds=parse_conds(line.split(' CONDS ',1)[1].split(' VHITS ')[0])
                nn=re.search(r'-n(\d+)',line);n=int(nn.group(1)) if nn else (6 if line.startswith('inw') else 5)
                inputkeys,inputanglekeys,eqclasses,trivialquads=gpu_miner.input_keys_and_filters(conds,n)
                xmap=gpu_miner.isosceles_x_map(inputanglekeys)
                if gpu_miner.angle_fan_decoys(conds,n):continue
            except Exception:continue
            hits=[]
            for z in lines[i+1:i+16]:
                if not z.startswith('  ') or 'HIT ' not in z:
                    if z and not z.startswith('  '):break
                    continue
                try:h=ast.literal_eval(z.split(None,2)[2])
                except Exception:continue
                try:
                    if gpu_miner.object_hit_input_trivial(h,xmap,inputanglekeys):continue
                    if gpu_miner.line_hit_input_trivial(h,inputkeys,inputanglekeys,n):continue
                except Exception:pass
                hits.append(h)
            if hits:
                tag=line.split()[0]
                key=(tag,tuple(map(str,conds)))
                fams[key]=(fn,tag,conds,n,hits,(v,a,o))
    return list(fams.values())

def priority(row):
    fn,tag,conds,n,hits,counts=row
    types=[c[0] for c in conds]
    nonlinear=sum(t in ('prod','sum','ang2','area') for t in types)
    score=10*min(len(hits),4)-4*nonlinear+sum(counts)
    if any(t in ('prod','sum','ang2') for t in types):score-=8
    if 'tg' in fn:score-=3
    if 'in' in fn:score-=2
    if all(t in ('eq','ang') for t in types):score+=15
    return score

def hit_priority(h):
    order={'pencil':0,'concyc':1,'coll3':2,'on':3,'mid':4,'perp':5,'para':6,'linecoin':7,'vperp':8,'vpara':9,'veq':10,'vang':11,'vprod':12}
    return order.get(h[0],20)

def validate_one(conds,n,h,seed):
    inst=solve_family(conds,n,seed=seed,batch=520,need=5)
    if len(inst)<4:return 'underdet',[],[]
    full=[target_res(P,h) for P in inst]
    if max(full)>2e-8:return 'notexact',full,[]
    rel=[]
    for k,c in enumerate(conds):
        sub=[x for j,x in enumerate(conds) if j!=k];vals=[]
        for sd in range(seed+101+37*k,seed+105+37*k):
            try:z=solve_family(sub,n,sd,batch=448,need=2)
            except Exception:continue
            vals += [target_res(P,h) for P in z[:2] if target_res(P,h)<100]
            if len(vals)>=3:break
        rel.append((k,c,vals))
    if any(vals and max(vals)<2e-8 for k,c,vals in rel):return 'decoy',full,rel
    if all(vals and max(vals)>1e-5 for k,c,vals in rel):return 'PROMISING',full,rel
    return 'unclear',full,rel

def main(worker=0,nworkers=1):
    pats=['g23w*.log','tgAw*.log','inAw*.log','cm2w*.log','g22w*.log','tg9w*.log','in7w*.log']
    files=sorted(sum((glob.glob('/home/ubuntu/repos/geosearch/'+p) for p in pats),[]))
    fams=parse_logs(files)
    fams=sorted(fams,key=priority)
    fams=[x for i,x in enumerate(fams) if i%nworkers==worker]
    print('queue',len(fams),'worker',worker,flush=True)
    outfn='/home/ubuntu/repos/geosearch/triage_results%d.log'%worker
    for row in fams[:120]:
        fn,tag,conds,n,hits,counts=row
        hits=sorted(hits,key=hit_priority)[:2]
        for hi,h in enumerate(hits):
            seed=abs(hash((tag,str(h))))%5000+7
            try:status,full,rel=validate_one(conds,n,h,seed)
            except Exception as e:
                print('ERR',tag,h,repr(e),flush=True);continue
            with open(outfn,'a') as f:
                f.write('\n%s %s %s\n conds %r\n hit %r\n full %s\n'%(status,tag,time.strftime('%H:%M'),conds,h,[float(x) for x in full[:6]]))
                for k,c,vals in rel:f.write(' relax%r %s\n'%(c,[float(x) for x in vals[:5]]))
                f.flush()
            print(status,tag,h,flush=True)
if __name__=='__main__':main(int(sys.argv[1]) if len(sys.argv)>1 else 0,int(sys.argv[2]) if len(sys.argv)>2 else 1)
