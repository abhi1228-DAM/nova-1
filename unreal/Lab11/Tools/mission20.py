"""One Unreal session with balance, path monitoring and RGB manipulation."""
import argparse
import fcntl
import json
import re
import secrets
import subprocess
import time
import numpy as np

from balance16 import ROOT, REPORT, Biped, episode, policy
from cell19 import Cell
from check19 import require, verify


def validate(record):
    text=record['events']
    case=record['case']
    b=record['balance']
    trace=record['trace']
    layout=record['layout']
    events=re.findall(r'V20 (START|RECOVERED|HOLD|RESUME|AT TABLE|STOP|INVALID)',text)
    require(text.count('V20 START layout='+layout)==1,'Wrong session layout')
    require('CELL STOP' not in text and 'BALANCE STOP' not in text,'Transport failure')
    require(any(f"BALANCE frame={b['steps']} " in line and f"status={b['status']}" in line for line in text.splitlines()),'Unconfirmed balance')
    if case=='push':
        require(b['status']==-1 and events==['START','STOP'] and 'V20 STOP BALANCE' in text,'Expected balance stop')
    else:
        require(b['status']==1 and b['steps']==200,'Did not recover')
        if case=='jam':
            require(events==['START','RECOVERED','HOLD','STOP'] and 'V20 STOP ROUTE' in text,'Expected route stop')
        else:
            require(events==['START','RECOVERED','HOLD','RESUME','AT TABLE'],'Invalid route events')
            paused=re.findall(r'V20 (?:HOLD|RESUME) walk=([\d.]+)',text)
            require(len(paused)==2 and paused[0]==paused[1],'Motion advanced on hold')
            require(text.count('CELL END')==1 and text.index('CELL END')>text.index('V20 AT TABLE'),'Invalid completion order')
            if case=='blind':
                require('CELL END phase=9 scans=1' in text and not trace,'Blind pickup permitted')
                return 'stopped at perception'
            require(case=='normal','Unknown scenario')
            actions=verify(layout,trace,text)
            if 'instruction' in record:
                from intent21 import order_for
                g=record['gait']
                if record.get('adaptive'):
                    force=np.linalg.norm(g['force_N'])
                    push=f"V22 PUSH frame={g['onset']+1} N={force:.3f}"
                    hip,roll,phase=g['correction']
                    adjust=f"V22 ADAPT frame={g['ready']+1} hip={hip:.3f} roll={roll:.3f} phase={phase:.3f}"
                    require(text.index(push)<text.index(adjust)<text.index('V21 GAIT'),'Missing recovery evidence')
                require(g['arrived'] and g['switches']>=8 and 1.91<=g['x']<=1.97 and abs(g['y'])<=.12,'Bad gait')
                receipt=f"V21 GAIT frames={g['steps']} x={g['x']:.4f} y={g['y']:.4f}"
                require(text.index('V20 RESUME')<text.index(receipt)<text.index('V20 AT TABLE'),'Unverified gait')
                require([a['item'] for a in actions]==order_for(record['instruction']),'Wrong task order')
                require(record['grounded']==[('red','blue')[actions[0]['item']]],'Wrong visual instruction')
                require(record['confirmations']==[['square','circle']]*3,'Missing visual agreement')
            return 'two placements verified'
    require(not trace and 'CELL END' not in text and 'LAB11 ARRIVED' not in text,'Unexpected movement')
    return 'stopped at '+('balance' if case=='push' else 'route')


def run(layout,case,instruction=None,adaptive=False):
    gait=None
    confirmations=[]
    grounded=[]
    if instruction is not None:
        from intent21 import order_for,confirm,DirectedCell,ground
        from walk21 import Walker,walk
        priority=order_for(instruction)
        net=Walker()
    key=secrets.token_hex(12)
    base=REPORT/key
    log=REPORT/'play.log'
    start=time.monotonic()
    cmd=['bash','Preview.command','-Unified','-BalanceSession='+key,'-CellSession='+key,'-Layout='+layout]
    if case=='jam':
        cmd.append('-JamGate')
    if instruction is not None:
        cmd.append('-Learned21')
    if adaptive:
        from recovery22 import approach
        walk=approach
        cmd.append('-Adaptive22')
    actor=policy(33)
    env=Biped(case=='push')
    proc=subprocess.Popen(cmd,cwd=ROOT)
    def transmit(packet,suffix):
        path=base.with_suffix(suffix)
        tmp=base.with_suffix('.tmp')
        tmp.write_bytes(packet.tobytes())
        tmp.replace(path)
        limit=time.monotonic()+(120 if packet[0]==1 else 20)
        while path.exists():
            if proc.poll() is not None or time.monotonic()>limit:
                raise RuntimeError(f'No acknowledgement for {suffix} {packet[0]}')
            time.sleep(.002)
        if suffix=='.step' and packet[1]==0:
            image=base.with_suffix('.rgb')
            rgb=np.fromfile(image,dtype=np.uint8).reshape(512,512,3)
            image.unlink()
            if case=='blind':
                rgb.fill(0)
            elif instruction is not None:
                try:
                    if not confirmations:
                        grounded.append(ground(rgb,instruction))
                    confirmations.append(confirm(rgb))
                except Exception as exc:
                    raise ValueError('Local visual check failed') from exc
            return rgb
    try:
        balance=episode(env,16000,actor,lambda p:transmit(p,'.pose'))
        trace=[]
        if balance['status']==1 and case!='jam':
            if instruction is not None:
                gait=walk(env,net,lambda p:transmit(p,'.stride'))
                require(gait['arrived'],'Approach failed')
                cell=DirectedCell(lambda p:transmit(p,'.step'),list(map(int,layout)),priority)
            else:
                cell=Cell(lambda p:transmit(p,'.step'),list(map(int,layout)))
            try:
                trace=cell.run()
            except ValueError as exc:
                cell.emit(9)
                if case!='blind' or 'Uncertain marker' not in str(exc):
                    raise
        code=proc.wait(timeout=100)
        require(code==0,'Unreal exited with error')
        lines=log.read_text(errors='replace').splitlines()
        events='\n'.join(line.split('LogTemp: ')[-1] for line in lines
                         if re.search(r'LogTemp: (?:Display|Warning|Error): (V22 |V21 |V20 |BALANCE |CELL |LAB11 ARRIVED)',line))
        record=dict(layout=layout,case=case,balance=balance,trace=trace,events=events,seconds=round(time.monotonic()-start,2))
        if instruction is not None:
            record.update(instruction=instruction,gait=gait,confirmations=confirmations,grounded=grounded)
        if adaptive:
            record['adaptive']=True
        record['result']=validate(record)
        output=REPORT/('v22' if adaptive else 'v21' if instruction is not None else 'v20')
        output.mkdir(exist_ok=True)
        suffix='-'+('red','blue')[priority[0]] if instruction is not None else ''
        (output/f'{case}-{layout}{suffix}.json').write_text(json.dumps(record,indent=2)+'\n')
        print(case,layout,record['result'],record['seconds'],'s',flush=True)
    finally:
        for ext in ['.pose','.stride','.step','.rgb','.tmp']:
            base.with_suffix(ext).unlink(missing_ok=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--adaptive',action='store_true')
    parser.add_argument('--instruction')
    parser.add_argument('--layout',default='021')
    parser.add_argument('--case',choices=['normal','push','jam','blind'],default='normal')
    args=parser.parse_args()
    if args.adaptive and not args.instruction:
        parser.error('Adaptive mode requires an English instruction')
    if sorted(args.layout)!=list('012'):
        parser.error('Use one permutation of 012')
    REPORT.mkdir(exist_ok=True)
    with (REPORT/'queue.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        run(args.layout,args.case,args.instruction,args.adaptive)
