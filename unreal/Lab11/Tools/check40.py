"""Match a completed controller trial to Unreal's start, load and finish events."""
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1] / 'Reports'


def match(controller, editor):
    pattern = r'NOVA40 seed (\d+) tick (\d+) force (\d+) result (-?\d+)'
    events = {}
    for seed, tick, force, result in re.findall(pattern, editor):
        events.setdefault(int(seed), []).append([int(tick), int(force), int(result)])
    for line in reversed(controller.splitlines()):
        if not line.startswith('{'):
            continue
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if r['result'] != 'complete' or not r['applied']:
            continue
        rows = events.get(r['seed'], [])
        if (rows and rows[0] == [1, 0, 0] and rows[-1] == [r['ticks'], 0, 1]
                and any(1 < t < r['ticks'] and f == r['applied'][0] for t, f, _ in rows[1:-1])):
            return dict(controller=r, editor_ticks_force_result=rows)
    raise ValueError('No matching completed mission yet')


if __name__ == '__main__':
    stage = Path((ROOT/'stage40.txt').read_text().strip())
    proof = match((ROOT/'live40.log').read_text(), (stage/'Reports/Editor40.log').read_text(errors='replace'))
    (ROOT/'verified40.json').write_text(json.dumps(proof, indent=2))
    print(proof['controller']['seed'], proof['editor_ticks_force_result'])
