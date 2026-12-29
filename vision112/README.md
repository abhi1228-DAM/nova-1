# NOVA-1 Vision Lab v1.12

Standalone browser experiment alongside Unreal Lab11. Use Python 3 and Node with npm.
Run from this directory.

```sh
npm pack three@0.160.0 --silent
tar -xf three-0.160.0.tgz package/build/three.min.js package/LICENSE
python3 build.py
python3 server.py
```

With a prebuilt HTML you can skip straight to server.py or open the HTML offline.
The optional Check with Qwen button sends only the simulated snapshot and target IDs to the local Python service. Requires Ollama running locally with qwen3-vl:2b-instruct installed. Model feedback is advisory. Ctrl+C stops the server.

Select Pack all, Scan & run, Move target during Approach, then approve the lift. Repeat on new layout recalls the order. Operator enters freezes the simulation until Reset. Export trace downloads session events. The 100-scene test measures pixel localisation against simulated positions only. It replaces the current layout.

Three.js draws a calibrated RGB image. brain.js segments fixed colours, chooses an arm, sequences poses and checks reach. robot.js solves arm geometry. The scene uses scripted attachment, simulated operator events and known tray positions. No physical dynamics, independent safety certification, learned motor policy, Helix integration or hardware control. Earlier labs are embedded for comparison.
