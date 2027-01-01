"""Isolated protocol test. No writes to the running editor's session."""
import subprocess, sys, time, tempfile, struct
from pathlib import Path

with tempfile.TemporaryDirectory() as tmp:
    folder=Path(tmp)
    pose=folder/'pose309.bin'
    ack=folder/'ack309.txt'
    p=subprocess.Popen([sys.executable,str(Path(__file__).with_name('live309.py')),tmp])
    try:
        seq=0
        released=False
        deadline=time.monotonic()+90
        while time.monotonic()<deadline:
            if p.poll() is not None:raise RuntimeError('Worker exited')
            time.sleep(.004)
            if not pose.exists():continue
            f=struct.unpack('<45d',pose.read_bytes())
            if f[44]==seq:continue
            assert f[44]==seq+1
            seq+=1
            cmd='tick'
            if seq==1:
                ack.write_text('0 tick')
                time.sleep(.1)
                assert struct.unpack('<45d',pose.read_bytes())[44]==1
            if f[42]==2 and f[1]>=2.6 and not released:
                scans_at_release=f[43]
                cmd='open'
                released=True
            if released and f[4]==1 and f[42]==3:
                assert f[3]>=1 and f[43]>scans_at_release and f[2]>=2, f
                print('Regrasp verified on frame',seq,'after',int(f[43]),'RGB scans')
                break
            ack.write_text(f'{seq} {cmd}')
        else:raise TimeoutError('No regrasp')
    finally:
        p.terminate()
        p.wait(timeout=10)
