from pathlib import Path
import sys,re
p=Path(sys.argv[1] if len(sys.argv)>1 else 'Reports/play.log')
lines=[x.split('LAB11 ')[1] for x in p.read_text(errors='replace').splitlines() if 'LAB11 ' in x]
def check(ok,why):
 if not ok: raise SystemExit('FAIL or incomplete run — '+why)
expected='depth BLOCK depth ALLOW ARRIVED GRASP RETURN depth ALLOW ARRIVED GRASP RETURN'.split()
check([x.split()[0] for x in lines[:12]]==expected,'expected block then two fetches')
for i in (0,2,7):
 m=re.search(r'(?:bottle|target) pixels (\d+) barrier pixels (\d+)',lines[i])
 check(m and 90<=int(m[1])<=175 and 950<=int(m[2])<=1100,'depth mask')
for i,d in [(3,24),(8,-24)]:
 check(float(lines[i].split()[-1])==d,'wrong side')
 xyz=list(map(float,re.findall(r'=([-\d.]+)',lines[i+3])))
 check(len(xyz)==3 and max(abs(a-b) for a,b in zip(xyz,[-168,-19,135]))<.5,'return pose')
print('PASS  1 blocked route, 2 opposite detours, 2 simulated returns within 0.5 cm of expected pose')
