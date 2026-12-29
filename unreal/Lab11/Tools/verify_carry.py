"""Check one completed sphere mission from the Unreal queue."""
from pathlib import Path
import math
import re
import sys


def verify(log):
    events = [line.split("Display: ")[-1].strip() for line in log.splitlines()]
    if any("DUAL BLOCK" in line or "LAB17 STOP" in line for line in events):
        raise ValueError("Motion stopped")
    cursor = 0
    for pattern in (
        r"LAB17 BEGIN 2",
        r"DUAL CONTACT side=(-?1) gap=([0-9.]+)",
        r"LAB11 GRASP",
        r"DUAL RETURN gap=([0-9.]+)",
        r"LAB16 DELIVER id=2 side=(-?1) error=([0-9.]+)",
        r"LAB11 RETURN X=([-\d.]+) Y=([-\d.]+) Z=([-\d.]+)",
        r"LAB17 DONE 0 2",
        r"LAB17 COMPLETE",
    ):
        while cursor < len(events):
            match = re.fullmatch(pattern, events[cursor])
            cursor += 1
            if match:
                break
        else:
            raise ValueError("Missing event " + pattern)
        if pattern.startswith("DUAL") and abs(float(match.groups()[-1])-8) > .4:
            raise ValueError("Unexpected hand separation")
        if "DELIVER" in pattern and float(match[2]) >= .5:
            raise ValueError("Delivery missed")
        if "LAB11 RETURN" in pattern and math.dist(tuple(map(float, match.groups())), (-168, 0, 135)) >= .5:
            raise ValueError("Off-centre return")


if __name__ == "__main__":
    verify(Path(sys.argv[1]).read_text(errors="replace"))
    print("PASS - two-hand contact and centred return")
