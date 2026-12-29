"""Run with mjpython on macOS."""
import time
import mujoco.viewer
from walk import ROOT, M, mj, json, rollout

p = json.loads((ROOT/'gait.json').read_text())
scene = mj.MjModel.from_xml_path(str(ROOT.parent/'biped'/'biped.xml'))
display = mj.MjData(scene)
mj.mj_forward(scene,display)
with mujoco.viewer.launch_passive(scene,display) as view:
    view.cam.distance = 3.6
    view.cam.azimuth = 115
    view.cam.elevation = -14
    def render(model, data):
        if not view.is_running():
            raise SystemExit
        with view.lock():
            display.qpos[:] = data.qpos
            display.qvel[:] = data.qvel
            mj.mj_forward(scene,display)
            view.cam.lookat[:] = (data.qpos[0],data.qpos[1],.78)
        view.sync()
        time.sleep(max(0.,start+data.time-time.monotonic()))
    while view.is_running():
        start=time.monotonic()
        print(rollout(p,seconds=10,viewer=render))
