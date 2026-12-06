import json,glob,sys,os
"""mine geogen json outputs: dedupe theorems, sort by rank, filter types."""
def mine(pattern='/tmp/grun*/Examples/Output/JsonOutput/*.json',outfile=None,minrank=0,types=None):
    best={}
    files=sorted(glob.glob(pattern))
    nload=0
    for f in files:
        try:
            d=json.load(open(f))
        except Exception:
            continue
        nload+=1
        for t in d:
            ts=t['TheoremString'];r=t['Ranking']['TotalRanking']
            ty=ts.split(':')[0]
            if types and ty not in types: continue
            if r<minrank: continue
            if ts not in best or r>best[ts][0]:
                best[ts]=(r,t['ConfigurationString'],ty,f)
    rows=sorted(best.items(),key=lambda kv:-kv[1][0])
    lines=[]
    lines.append(f'mined {len(rows)} unique theorems from {nload} files (minrank {minrank})')
    for ts,(r,cfg,ty,f) in rows:
        lines.append(f'\n### rank {r:.0f} [{ty}] {ts}\nconfig: {cfg[:400]}')
    out='\n'.join(lines)
    if outfile: open(outfile,'w').write(out)
    else: print(out[:6000])
    print(f'total {len(rows)}',file=sys.stderr)
if __name__=='__main__':
    import sys
    types={'ConcyclicPoints','ConcurrentLines','CollinearPoints'}
    mine(outfile=sys.argv[1] if len(sys.argv)>1 else None,types=types)
