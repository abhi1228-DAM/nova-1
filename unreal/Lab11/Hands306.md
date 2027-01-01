# NOVA-1 • Two-hand demonstration

Run `bash RunHands.command` in unreal/Lab11 on the configured Mac. If the editor opens in edit mode press Play. Space pauses and R restarts. A separate project copy is compiled when the existing simulation is open.

Both arms follow a nine-second approach, closure, lift, transfer, release and return cycle. The cube, cylinder and sphere rotate through the centre station. The controller uses known object dimensions for the finger offsets and checks both wrist positions before moving the object. A reach error pauses motion.

This mode uses procedural, variable-length finger meshes and scripted object motion. It has no contact solver, measured pressure feedback or learned five-finger policy. The existing physics mode remains separate.

Run `c++ -std=c++17 Tools/test_hands306.cpp -o /tmp/nova306 && /tmp/nova306` to check ideal reach, timing and surface geometry. Visual alignment must be checked in Unreal.
