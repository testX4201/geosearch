exec(open('g8port.py').read().split("if __name__=="[0])
gq=gen_cyc(4,5)
pts=gq[0]
for sigma in [440,460,480,500,540]:
    worst=0;n=0;best=9
    for angP in np.linspace(95,150,12):
        angQ=sigma-angP
        if angQ<60 or angQ>170: continue
        r=analyze(pts,angP,angQ)
        if r is None: continue
        out,P,Q,X,Y=r
        worst=max(worst,out['PX=PB'])
        best=min(best,out['PX=PB'])
        n+=1
    print('sigma',sigma,'PX=PB worst %.3f best %.3f n %d'%(worst,best,n) if n else 'empty')
