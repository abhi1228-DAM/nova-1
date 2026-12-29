"""Run with mjpython preview.py crossing on macOS."""
import argparse
import time
import mujoco.viewer
from lab import mj, scene, run


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('case', nargs='?', default='crossing', choices=['crossing','terrain','push'])
    parser.add_argument('--seed', type=int)
    parser.add_argument('--baseline', action='store_true')
    args = parser.parse_args()
    seed = args.seed if args.seed is not None else int(args.case=='terrain')
    model, display = scene(args.case,seed)
    with mujoco.viewer.launch_passive(model,display) as view:
        view.cam.distance = 4.4
        view.cam.azimuth = 120
        view.cam.elevation = -18
        def render(_, data):
            if not view.is_running():
                raise SystemExit
            with view.lock():
                display.qpos[:] = data.qpos
                display.qvel[:] = data.qvel
                display.mocap_pos[:] = data.mocap_pos
                display.xfrc_applied[:] = data.xfrc_applied
                display.time = data.time
                mj.mj_forward(model,display)
                view.cam.lookat[:] = (data.qpos[0]+.4,0,.72)
            view.sync()
            time.sleep(max(0,start+data.time-time.monotonic()))
        while view.is_running():
            start = time.monotonic()
            print(run(args.case,seed,not args.baseline,render),flush=True)

if __name__=='__main__':
    main()
