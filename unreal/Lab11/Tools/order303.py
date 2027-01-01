"""Local English two-cube instructions with strict order and grounded RGB picks."""
import json
import re
import sys
import tempfile
from pathlib import Path
import mujoco as mj
from sort302 import Sort, NAMES, REPORT, COMMAND
from live40 import run

DEFAULT = 'Pick up the green cube first, then move the red cube.'
EXAMPLE = 'Pick up the red cube first, then move the green cube.'
ITEM = r'(?:(?:pick up|pick|move|place|sort) )?(?:the )?(red|green)(?: (?:cube|block))?'


def parse_order(text):
    s=' '.join(text.lower().strip().rstrip('.!').split())
    match=re.fullmatch(r'(?:please )?(?:first,? )?'+ITEM+r'(?: first)?(?:,? (?:and )?then | before )'+ITEM+r'(?: second)?',s)
    if not match or match[1]==match[2]:
        raise ValueError('Name both cubes in order. Example: '+DEFAULT)
    return tuple(NAMES.index(c) for c in match.groups())


def submit(text):
    parse_order(text)
    REPORT.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile('w',dir=REPORT,delete=False) as f:
        f.write(text)
    Path(f.name).replace(REPORT/'request303.txt')
    print('Next mission:',text)


class Ordered(Sort):
    def trial(self,cam,seed,text,fault=False,save=False):
        if self.stream:
            path=REPORT/'request303.txt'
            text=path.read_text() if path.exists() else DEFAULT
        self.requested=parse_order(text)
        if self.stream:
            (self.stream.path.parent/'active303.txt').write_text(NAMES[self.requested[0]])
        result=super().trial(cam,seed,COMMAND,False,save)
        result.update(instruction=text,requested=[NAMES[i] for i in self.requested])
        if result['result']=='complete' and result['order']!=result['requested']:
            raise RuntimeError('Instruction order violated')
        return result


def bench():
    e=Ordered()
    rows=[]
    with mj.Renderer(e.m,height=320,width=320) as cam:
        for seed in range(97000,97010):
            for text in [DEFAULT,EXAMPLE]:
                r=e.trial(cam,seed,text,save=True)
                rows.append(r)
                print(seed,r['requested'][0],r['blocked'],r['result'],r['order'],flush=True)
    (REPORT/'orders303.json').write_text(json.dumps(rows,indent=2))


if __name__=='__main__':
    if sys.argv[1]=='say':
        try:
            submit(' '.join(sys.argv[2:]))
        except ValueError as exc:
            raise SystemExit(str(exc))
    elif sys.argv[1]=='bench':
        bench()
    else:
        run(Path(sys.argv[1]),Ordered,92000)
