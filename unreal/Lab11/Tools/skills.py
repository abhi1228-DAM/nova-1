"""V1.8 task-level imitation of successful Unreal object retrievals."""
import argparse
import json
import re
import sqlite3
from nova import ROOT, connect, describe, digits, execute, verify


def extract(log):
    starts = re.findall(r'LAB17 BEGIN ([012]{1,3})\s*$', log, re.M)
    if len(starts) != 1:
        raise ValueError('Expected one demonstration.')
    seq = starts[0]
    if verify(log, list(map(int,seq)), 0) != (seq,'complete'):
        raise ValueError('Incomplete demonstration.')
    expected = ['BEGIN']
    for _ in seq:
        expected.extend('PLAN ALLOW ARRIVED GRASP DELIVER RETURN DONE'.split())
    expected.append('COMPLETE')
    events = re.findall(r'LAB1[167] (BEGIN|PLAN|ALLOW|ARRIVED|GRASP|DELIVER|RETURN|DONE|COMPLETE|STOP|BLOCK)\b([^\r\n]*)',log)
    if [key for key,_ in events] != expected:
        raise ValueError('Unexpected or missing task phase.')
    actions=[]
    for i,item in enumerate(map(int,seq)):
        phases=dict(events[1+i*7:8+i*7])
        m=re.fullmatch(r' id=([012]) y=(-?[\d.]+) side=(-?1)',phases['PLAN'])
        if not m or int(m[1])!=item:
            raise ValueError('Wrong object.')
        y,side=float(m[2]),int(m[3])
        if min(abs(y-z) for z in (-14,0,14))>.6 or side!=(1 if y>0 else -1):
            raise ValueError('Unexpected pickup.')
        match=re.fullmatch(fr' id={item} side={side} error=([\d.]+)',phases['DELIVER'])
        if not match or not 0<=float(match[1])<.5:
            raise ValueError('Unverified delivery.')
        xyz=list(map(float,re.findall(r'=([-\d.]+)',phases['RETURN'])))
        if len(xyz)!=3 or max(abs(a-b) for a,b in zip(xyz,[-168,0 if item==2 else side*19,135]))>=.5:
            raise ValueError('Unexpected return position.')
        actions.append(dict(item=item,y=y,side=side))
    return actions


def initialise(db):
    db.execute('CREATE TABLE IF NOT EXISTS skills (name TEXT PRIMARY KEY, demo TEXT NOT NULL)')


def teach(db,name,log):
    actions=extract(log)
    with db:
        db.execute('INSERT INTO skills VALUES(?,?)',(name,json.dumps(actions)))
    return actions


def load(db,name):
    row=db.execute('SELECT demo FROM skills WHERE name=?',(name,)).fetchone()
    if not row:
        raise ValueError('Unknown skill.')
    return json.loads(row[0])


def compare(demo,replay):
    if [a['item'] for a in demo]!=[a['item'] for a in replay]:
        raise ValueError('Object order changed.')
    return dict(delivered=len(demo),
                changed_pickups=sum(abs(a['y']-b['y'])>1 for a,b in zip(demo,replay)),
                changed_arms=sum(a['side']!=b['side'] for a,b in zip(demo,replay)))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['teach','list','replay'])
    parser.add_argument('name',nargs='?')
    parser.add_argument('--test',action='store_true')
    args=parser.parse_args()
    home=ROOT/('Reports' if args.test else 'Saved')
    home.mkdir(exist_ok=True)
    db=connect(home/'nova17.sqlite')
    initialise(db)
    log=ROOT/'Reports/play.log'
    if args.action=='list':
        for name, in db.execute('SELECT name FROM skills ORDER BY name'):
            print(name,describe(digits([a['item'] for a in load(db,name)])))
        return
    if not args.name or not re.fullmatch(r'[a-zA-Z0-9_-]{1,40}',args.name):
        parser.error('Use a short unique name with letters, numbers, underscores or hyphens.')
    if args.action=='teach':
        print('Saved',args.name,teach(db,args.name,log.read_text(errors='replace')))
        return
    demo=load(db,args.name)
    ids=[a['item'] for a in demo]
    print('Repeat by object identity in a different layout:',describe(digits(ids)),flush=True)
    if input('Run in Unreal? [y/N] ').lower()!='y':
        return
    if not execute(ids,db,None,args.test,reverse=True):
        raise ValueError('Replay incomplete.')
    print(compare(demo,extract(log.read_text(errors='replace'))))


if __name__=='__main__':
    try:
        main()
    except (ValueError,sqlite3.Error,OSError,EOFError) as exc:
        raise SystemExit(f'Stopped: {exc}')
