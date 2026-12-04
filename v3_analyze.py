# analyze v3 scan results: load hits, apply autokill+construction filters, output survivor table
import pickle,sys,os
sys.path.insert(0,'/tmp/geosearch_pack')
d=pickle.load(open('/tmp/v3scan_final.pkl','rb'))
print('keys:',list(d.keys())[:6] if isinstance(d,dict) else type(d))
if isinstance(d,dict):
    for k in list(d.keys())[:4]:
        v=d[k]
        print(k, type(v), len(v) if hasattr(v,'__len__') else v)
