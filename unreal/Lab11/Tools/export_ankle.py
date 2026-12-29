"""Generate the C++ policy from the existing PPO checkpoint. Requires NumPy."""
from pathlib import Path
import numpy as np
base=Path(__file__).resolve().parents[1]
with np.load(base.parent.parent/'rl/standing/weights.npz',allow_pickle=False) as weights:
    lines=['#pragma once','namespace NovaAnkle {']
    for i,shape in enumerate([(32,2),(32,32),(1,32)]):
        for prefix,dims in [('w',shape),('b',shape[:1])]:
            name=prefix+str(i)
            matrix=weights[name]
            if matrix.shape!=dims or not np.isfinite(matrix).all():
                raise ValueError(name)
            lines.append('inline constexpr double '+name+'[] = {')
            flat=matrix.flatten()
            for j in range(0,len(flat),8):
                lines.append(','.join(format(float(v),'.10g') for v in flat[j:j+8])+',')
            lines.append('};')
    lines.append('}')
    (base/'Source/NovaMotion/AnkleWeights.h').write_text('\n'.join(lines)+'\n')
