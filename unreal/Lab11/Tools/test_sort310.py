from sort310 import *
assert order('Please sort the sphere then cube then cylinder.')==[2,0,1]
assert order('sort all')==[]
for bad in ['sort cube then cube','drop everything','sort cone']:
    try:order(bad)
    except ValueError:continue
    raise AssertionError(bad)
rows=[]
for k,task in enumerate(['sort all','sort cube then cylinder then sphere','move sphere then cube','pick up the cylinder then sphere']):
    for name,p in [('fixed',[1,1,1]),('learned',json.loads(POLICY.read_text())['actions'])]:
        row=episode(31100+k,order(task),p)
        row.update(task=task,mode=name)
        rows.append(row)
        print(name,row['seed'],row['ok'],row['final_mm'],flush=True)
Path('Reports/results310.json').write_text(json.dumps(rows,indent=2)+'\n')
for row in rows:
    assert row['ok'] and len(row['steps'])==3, row
    requested=order(row['task'])
    chosen=[s['shape'] for s in row['steps']]
    assert sorted(chosen)==[0,1,2] and chosen[:len(requested)]==requested
    assert next(s['intercept'] for s in row['steps'] if s['shape']==2)
