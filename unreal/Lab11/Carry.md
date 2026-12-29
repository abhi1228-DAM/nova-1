# Two-hand sphere return

Run in the Lab11 directory with Unreal Engine 5.9 on macOS.

    bash compile.sh
    bash Preview.command -NovaQueue -NovaItems=2 -MovingGate
    python3 Tools/verify_carry.py Reports/play.log

The moving barrier triggers a hold and resume. The selected arm lifts the sphere clear of the table. The opposite arm moves inward to support it. During the return, both IK targets follow the walking torso. The HUD shows TWO-HAND RETURN. Bottle and cube tasks retain the single-arm pose.

The 8 cm sphere follows the midpoint between two virtual hand targets. The controller stops if either return target misses by over 4 mm. These are kinematic checks. The simulator does not measure grip force, slipping or load balance. The queue exits automatically when complete. For interactive viewing, use the Unreal Editor with the game argument -NovaFetch=2 or run bash Preview.command -NovaFetch=2.

![Unreal sphere return](Evidence/carry.png)
