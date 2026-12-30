"""Offscreen camera regression only. The live camera belongs to Unreal."""
import itertools
import json
import numpy as np
from cell19 import Cell, REPORT, mj, detect


def trial(order):
    scans=[]
    option=mj.MjvOption()
    option.geomgroup[3]=0
    def send(packet):
        if packet[1]!=0:
            return
        renderer.update_scene(cell.d,camera="top",scene_option=option)
        rgb=renderer.render()
        seen=detect(rgb)
        errors=[float(np.linalg.norm(seen[j]-cell.d.xpos[j+1,:2])*1000) for j in range(3)]
        scans.append(dict(errors_mm=errors))
        return rgb
    cell=Cell(send,order)
    with mj.Renderer(cell.m,512,512) as renderer:
        trace=cell.run()
    placement=[float(1000*np.linalg.norm(cell.d.xpos[j+1]-[.32 if j!=2 else .18,(1-order.index(j))*.14,1.17])) for j in range(3)]
    if max(placement)>6 or len(scans)!=3:
        raise ValueError('Failed placement')
    return dict(layout=order,scans=scans,trace=trace,placement_mm=placement)


if __name__=='__main__':
    REPORT.mkdir(exist_ok=True)
    rows=[trial(o) for o in itertools.permutations(range(3))]
    (REPORT/'rgb19.json').write_text(json.dumps(rows,indent=2))
    print(len(rows),'layouts, maximum placement error in mm',max(max(r['placement_mm']) for r in rows))
