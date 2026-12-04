# v3 analysis: cross-diff bicentric hits vs control, apply triviality filters, output survivors
import pickle,sys
sys.path.insert(0,'/tmp/geosearch_pack')
d=pickle.load(open('/tmp/v3scan_final.pkl','rb'))
print('structure:',{k:(type(v).__name__,len(v) if hasattr(v,'__len__') else v) for k,v in d.items()} if isinstance(d,dict) else type(d))
