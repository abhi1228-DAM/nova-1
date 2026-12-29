"""Validate an integrated queue from filtered Unreal events."""
import json
import re
import sys
from pathlib import Path
import skills


def measure(text):
    actions=skills.extract(text)
    n=len(actions)
    def count(pattern):
        return len(re.findall(pattern,text))
    slots=list(map(int,re.findall(r'LAB20 AGREEMENT slot=(\d+)',text)))
    if slots!=[round(a['y']/14)+1 for a in actions]:
        raise ValueError('Missing or incorrect vision result')
    if count('PPO STABLE ticks=200')!=1 or count('LAB20 BLOCK|DUAL BLOCK|LAB17 STOP'):
        raise ValueError('Invalid preflight or blocked mission')
    if count('AEGIS HOLD')!=n or count('LAB16 RESUME')!=n:
        raise ValueError('Expected one moving barrier intervention per pickup')
    for label in ('CONTACT','RETURN'):
        gaps=re.findall('DUAL '+label+r'.*?gap=([\d.]+)',text)
        if len(gaps)!=sum(a['item']==2 for a in actions) or any(abs(float(g)-8)>.4 for g in gaps):
            raise ValueError('Invalid two-hand carry')
    if count('ROBOFIX frame lost')!=count('LAB17 RECOVERED'):
        raise ValueError('Unrecovered sensor error')
    return dict(deliveries=n,slots=slots,holds=count('AEGIS HOLD'),recoveries=count('LAB17 RECOVERED'),
                max_error_cm=max(map(float,re.findall(r'LAB16 DELIVER .*?error=([\d.]+)',text))))


if __name__=='__main__':
    for path in sys.argv[1:]:
        print(path,json.dumps(measure(Path(path).read_text(errors='replace'))))
