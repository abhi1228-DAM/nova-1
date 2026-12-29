"""Validate the isolated -NovaVerify run and reject incomplete or mixed logs."""
from pathlib import Path
import re
import sys

raw = Path(sys.argv[1] if len(sys.argv)>1 else "Reports/play.log").read_text(errors="replace")
events = [m[1] for m in re.finditer(r"LAB1[16] (.+)", raw)]
sequence = [e.split()[0] for e in events if not e.startswith(("SHAPE ", "depth "))]
delivery = "PLAN ALLOW ARRIVED GRASP DELIVER RETURN"
expected = ("PLAN BLOCK PLAN ALLOW HOLD RESUME ARRIVED GRASP DELIVER RETURN "
            + delivery + " " + delivery).split()
if sequence != expected:
    sys.exit(f"Unexpected or incomplete run {sequence}")
plans = [e for e in events if e.startswith("PLAN")]
if plans != ["PLAN id=1 y=0.00 side=-1", "PLAN id=0 y=0.00 side=-1",
             "PLAN id=2 y=-14.00 side=-1", "PLAN id=1 y=14.00 side=1"]:
    sys.exit(f"Unexpected targets {plans}")
times = [float(e.split()[-1]) for e in events if e.startswith(("HOLD ", "RESUME "))]
if not (times[0] == times[1] and 2 <= times[0] < 3):
    sys.exit("Motion advanced during hold or stopped at the wrong time")
returns = [e for e in events if e.startswith("RETURN")]
deliveries = [e for e in events if e.startswith("DELIVER")]
for i,(item,side) in enumerate([(0,-1),(2,-1),(1,1)]):
    prefix = f"DELIVER id={item} side={side} error="
    if not deliveries[i].startswith(prefix) or not 0 <= float(deliveries[i][len(prefix):]) < .5:
        sys.exit("Delivery mismatch")
    xyz = list(map(float,re.findall(r"=([-\d.]+)",returns[i])))
    if len(xyz)!=3 or max(abs(a-b) for a,b in zip(xyz,[-168,side*19,135])) >= .5:
        sys.exit("Wrong return location")
print("PASS blocked route, moving barrier hold/resume, three shuffled targets and both arms")
