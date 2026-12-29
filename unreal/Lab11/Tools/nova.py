"""NOVA 1.7: local planning and verified simulation history."""
import argparse
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import time
import urllib.request

from fetch import parse

ROOT = Path(__file__).resolve().parents[1]
NAMES = ('cube', 'bottle', 'sphere')
ALIASES = {'cube':0,'block':0,'bottle':1,'sphere':2,'ball':2,
           'క్యూబ్':0,'బాటిల్':1,'బంతి':2}
MODEL = 'qwen2.5:3b'
SYSTEM = """You plan simulated object retrieval. Return JSON only, for example
{"items":["bottle","cube"]}. Map ball to sphere and block to cube.
Only accept a clear positive request to fetch named objects. Keep their order.
Reject questions, unsupported objects, negation and other tasks with {"items":[]}.
The only valid names are cube, bottle, sphere. No other fields."""


def infer(text):
    payload = dict(model=MODEL, stream=False, format='json', keep_alive=0,
                   options={'temperature':0,'num_predict':80},
                   messages=[dict(role='system',content=SYSTEM),dict(role='user',content=text)])
    request = urllib.request.Request('http://127.0.0.1:11434/api/chat',
        json.dumps(payload).encode(), {'Content-Type':'application/json'})
    with urllib.request.urlopen(request, timeout=75) as response:
        return json.loads(json.load(response)['message']['content'])


def connect(path):
    db = sqlite3.connect(path)
    db.execute('CREATE TABLE IF NOT EXISTS runs (id INTEGER PRIMARY KEY, created INTEGER, plan TEXT, done TEXT, status TEXT)')
    return db


def last(db):
    row=db.execute("SELECT plan FROM runs WHERE status='complete' ORDER BY id DESC LIMIT 1").fetchone()
    if not row:
        raise ValueError('No completed sequence yet.')
    return [int(x) for x in row[0]]


def plan(text, db, model=infer):
    text=' '.join(text.casefold().split()).rstrip('.!?')
    if text in ('again','repeat','repeat that','do that again','మళ్ళీ'):
        return last(db), 'history'
    if not text or len(text)>240 or re.search(r"[^a-z0-9 ,.'\u0c00-\u0c7f]",text):
        raise ValueError('Ask for one to three named objects.')
    if re.search(r"\b(no|not|never|don|dont|avoid|skip|except|without|stop|cancel|ignore|instead|throw|drop|or|before|after|unless|if|only|twice|two|three)\b|\d",text):
        raise ValueError('Please use a positive request in execution order.')
    try:
        return [parse(text)], 'grammar'
    except ValueError:
        pass
    words=text.replace(',',' ').split()
    allowed=set('please could can would you kindly bring fetch get retrieve collect pick up me the a an my red white amber orange and then next first finally for i want need to followed by in order now'.split())
    if any(w not in allowed and w not in ALIASES for w in words):
        raise ValueError('Unknown word or object. Try "Fetch the bottle then the cube".')
    if not set(words).intersection(('bring','fetch','get','retrieve','collect','pick','want','need')):
        raise ValueError('Missing fetch instruction.')
    for color,obj in re.findall(r'\b(red|amber|orange|white) (\w+)',text):
        if ALIASES.get(obj)!={'red':1,'amber':0,'orange':0,'white':2}[color]:
            raise ValueError('Colour mismatch.')
    expected=[ALIASES[w] for w in words if w in ALIASES]
    if not 1<=len(expected)<=3:
        raise ValueError('Name one to three items.')
    normalized=re.sub(r"^(?:could|can|would) you (?:please )?", "", text)
    response=model(normalized)
    if response!={'items':[NAMES[i] for i in expected]}:
        raise ValueError('Planner disagreed with object list. No movement.')
    return expected, MODEL


def digits(ids):
    if not 1<=len(ids)<=3 or any(type(i)!=int or not 0<=i<=2 for i in ids):
        raise ValueError('Invalid task list.')
    return ''.join(map(str,ids))


def verify(log, ids, code):
    events=re.findall(r'LAB17 ([^\r\n]+)', log)
    if not events or events[0]!='BEGIN '+digits(ids):
        return '', 'unverified'
    done=''
    for event in events[1:]:
        if event.startswith('DONE '):
            n=len(done)
            if n>=len(ids) or event!=f'DONE {n} {ids[n]}':
                return '', 'unverified'
            done+=str(ids[n])
        elif event.startswith('STOP '):
            return done, 'stopped'
    ok=code==0 and done==digits(ids) and events[-1]=='COMPLETE'
    return done, 'complete' if ok else 'interrupted'


def execute(ids, db, fault, fast=False, reverse=False):
    seq=digits(ids)
    cmd=['bash','Preview.command','-NovaQueue','-NovaItems='+seq,'-Shuffle','-MovingGate']
    if reverse:
        cmd.append('-ReverseSlots')
    if fault:
        cmd.append({'once':'-DropFrame','persistent':'-DeadSensor'}[fault])
    if fast:
        cmd.extend(['-benchmark','-fps=20'])
    reports=ROOT/'Reports'
    reports.mkdir(exist_ok=True)
    lock=reports/'queue.lock'
    import fcntl
    with lock.open('a') as handle:
        fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if not (ROOT/'Binaries/Mac/libUnrealEditor-NovaMotion.dylib').exists():
            raise ValueError('Build with bash compile.sh first.')
        log=reports/'play.log'
        if log.exists():
            log.replace(reports/'previous.log')
        code=subprocess.call(cmd,cwd=ROOT)
        raw=log.read_text(errors='replace') if log.exists() else ''
        done,status=verify(raw,ids,code)
        with db:
            db.execute('INSERT INTO runs(created,plan,done,status) VALUES(?,?,?,?)',
                       (int(time.time()),seq,done,status))
        print(status, 'verified deliveries:',len(done),'/',len(seq))
        return status=='complete'


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('request',nargs='?')
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--fault',choices=['once','persistent'])
    parser.add_argument('--test',action='store_true',help='Use isolated test memory and fixed simulation timestep')
    args=parser.parse_args()
    folder=ROOT/('Reports' if args.test else 'Saved')
    folder.mkdir(exist_ok=True)
    db=connect(folder/'nova17.sqlite')
    while True:
        try:
            text=args.request or input('NOVA > ')
            if text.strip().lower() in ('exit','quit'):
                return 0
            if text.strip().lower()=='history':
                for ts,seq,done,status in db.execute('SELECT created,plan,done,status FROM runs ORDER BY id DESC LIMIT 10'):
                    print(time.ctime(ts), describe(seq),status,len(done),'deliveries')
            else:
                ids,source=plan(text,db)
                print(source, describe(digits(ids)),flush=True)
                if not args.dry_run and input('Run in Unreal? [y/N] ').lower()=='y':
                    if not execute(ids,db,args.fault,args.test) and args.request:
                        return 1
        except (ValueError,OSError,KeyError,TypeError,sqlite3.Error) as exc:
            print('Stopped:',exc)
            if args.request:
                return 1
        except EOFError:
            return 0
        if args.request:
            return 0


def describe(seq):
    return ' -> '.join(NAMES[int(x)] for x in seq)


if __name__=='__main__':
    sys.exit(main())
