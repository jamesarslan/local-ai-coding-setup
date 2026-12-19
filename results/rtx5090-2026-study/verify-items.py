import csv, json
from pathlib import Path
from collections import defaultdict
root=Path(__file__).resolve().parent
items=defaultdict(dict)
with (root/'audit/items.csv').open() as f:
    for row in csv.DictReader(f):
        part=items[row['model'],row['effort']]
        key=row['suite'],row['item']
        if key in part or row['passed'] not in ('0','1') or row['malformed']!='0':
            raise ValueError(row)
        part[key]=int(row['passed'])
for effort,n,totals in [
    ('high',488,dict(stock=393,v4=411,v3=403,nemo=391,qwen=391,sabi2=388,sabi3=387,inkling=367)),
    ('low',428,dict(stock=344,v4=359,sabi=340,sabi2=344,sabi3=346)),
    ('off',428,dict(sabi=347,sabi2=350,sabi3=352)),
    ('xhigh',488,dict(v4=406))]:
    ref=items['v4','high' if n==488 else 'low']
    for name,total in totals.items():
        data=items[name,effort]
        if len(data)!=n or data.keys()!=ref.keys() or sum(data.values())!=total:
            raise ValueError((name,effort,total,len(data),len(data.keys()^ref.keys())))
def pairs(a,b,mode,suite=None):
    ref,cand=items[a,mode],items[b,mode]
    keys=[key for key in ref if not suite or key[0]==suite]
    return [len(keys),sum(ref[k] for k in keys),sum(cand[k] for k in keys),
            sum(cand[k]>ref[k] for k in keys),sum(cand[k]<ref[k] for k in keys)]
with (root/'paired.csv').open() as f:
    for r in csv.DictReader(f):
        mode,group=r['suite'].split('_',1)
        suite=dict(overall=None,pi110='pi110_hard',bfcl='bfcl_v3',humaneval='humaneval_plus',gpqa='gpqa_diamond').get(group,group)
        result=pairs('stock','v4',mode,suite)
        if result!=[int(r[k]) for k in ['n','stock','cand','wins','losses']]:
            raise ValueError((r['suite'],result))
if list(map(sum,zip(*(pairs('sabi','sabi3',mode) for mode in ('off','low')))))!=[856,687,698,32,21]:
    raise ValueError('Sabi comparisons')
speed=json.loads((root/'audit/speed.json').read_bytes())
for r in speed['cuda']:
    if r['passed']!=r['total_tasks'] or r['passed']!=sum(i['pass'] for i in r['rows']):
        raise ValueError('CUDA checks')
if sum(i['pass'] for r in speed['metal']['runs'] for v in r.values() if isinstance(v,dict) for i in v['items'])!=20:
    raise ValueError('Metal checks')
print('Item audit passed across',len(items),'configurations and',sum(map(len,items.values())),'attempts')
