# NOVA-1 3.0.7 • Planar grip test

Run bash RunGrip.command in unreal/Lab11. Space pauses and R restarts. RunHands.command retains the earlier kinematic demo.

The ten independently timed pads act as 5 N/cm springs. Their combined bilateral normal load limits friction. A 500 Hz planar integrator advances the 180 g object under gravity and bounded tangential forces. Friction falls from 0.75 to 0.22 at 3.3 seconds and returns at 4.7 seconds. At 1.2 mm vertical slip, the controller increases pad compression. At 25 mm displacement the trial freezes. The display reports summed normal force and maximum downward slip.

The object stays centred laterally with fixed orientation. The model uses known shape dimensions and a flat support plane. No full rigid-body rotation, Chaos collisions, tactile sensors or hardware validation are implied. Links are procedural and finger joints are coupled within each digit.

Run c++ -std=c++17 Tools/test_grip307.cpp -o /tmp/test307 && /tmp/test307 for three shapes under nominal, low-friction, feedback-disabled and overloaded conditions.

[Cube](Evidence/V307/grip307-0.png) · [Cylinder](Evidence/V307/grip307-1.png) · [Sphere](Evidence/V307/grip307-2.png) · [Test results](Evidence/V307/tests.txt)
