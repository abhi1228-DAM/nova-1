"""Read-only inventory for the proposed Pi workcell. No motor access."""
import json, platform, shutil, subprocess
from pathlib import Path

model = Path('/proc/device-tree/model')
pci = shutil.which('lspci')
devices = subprocess.run([pci,'-nn'], capture_output=True, text=True, timeout=5).stdout if pci else ''
print(json.dumps(dict(
    os=platform.system(), architecture=platform.machine(),
    board=model.read_text().strip(chr(0)) if model.exists() else None,
    video_nodes=sorted(str(p) for p in Path('/dev').glob('video*')),
    pci_inventory_available=bool(devices),
    accelerator_candidates=[d for d in devices.splitlines() if 'deepx' in d.lower()],
    inference_verified=False, motors_enabled=False
),indent=2))
