"""Validate recorded sensor data only. No device access or actuator output."""
import json
import math
import sys
from pathlib import Path

TABLE = ('left_shoulder','left_pitch_arm','left_elbow','wrist_pitch','slide0','slide1')
FULL = TABLE + ('left_hip','left_knee','left_pitch','left_roll','right_hip',
                'right_knee','right_pitch','right_roll','left_lateral','right_lateral',
                'right_shoulder','right_pitch_arm','right_elbow')


def audit(lines, profile):
    joints = {'tabletop': TABLE, 'humanoid': FULL}[profile]
    previous = None
    count = 0
    for line in lines:
        row = json.loads(line)
        timestamp = row['time_ms']
        if type(timestamp) is not int or timestamp < 0:
            raise ValueError('Invalid monotonic timestamp')
        if previous is not None and not 0 < timestamp - previous <= 100:
            raise ValueError('Duplicate, reversed or missing samples')
        if row['estop'] is not False or row['faults'] != []:
            raise ValueError('Stop or fault recorded')
        if set(row['positions']) != set(joints):
            raise ValueError('Unexpected or missing feedback channel')
        for x in row['positions'].values():
            if type(x) not in (int, float) or not math.isfinite(x):
                raise ValueError('Invalid joint reading')
        previous = timestamp
        count += 1
    if count < 2:
        raise ValueError('Need at least two samples')
    return {'profile': profile, 'samples': count, 'actuation_enabled': False}


if __name__ == '__main__':
    with Path(sys.argv[2]).open() as lines:
        print(json.dumps(audit(lines, sys.argv[1])))
