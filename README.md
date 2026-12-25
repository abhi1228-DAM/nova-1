# NOVA-1 — Mini Physical AI Robot Platform (Layer 1 Simulation)

**Simulation only.** No physical robot, motor, sensor or hardware is validated by this build.
NOVA-1 is a mini NVIDIA-style physical-AI platform concept — brain + world model + digital
twin — with extra layers: AEGIS safety firewall, self-diagnosis, memory, one-shot learning,
and (later) morphing tools. Strategy: **deploy first, ask for funding after** — a live,
judge-commandable demo is the funding evidence.

## Run

Open `index.html` in any browser (no build step, no server needed), or:

```bash
cd ~/workspace/nova-1 && python3 -m http.server 8000
# open http://localhost:8000
```

## What judges can do

- Command the simulated tabletop robot (free text or presets): bring bottle, sort blocks,
  throw box, knock cup, enter human zone.
- For every command: planner steps → world-model predicted outcome with ghost path →
  AEGIS decision (**allow / approve / block**) with reasons → execution animation only if
  allowed (or human-approved) → audit log entry with hash.
- Unsafe commands are refused with the harmful future shown, not executed.
- Self-diagnosis panel: motor/sensor/battery/camera health, fault injection, self-heal.
- Memory panel: name/preference stored in browser `localStorage` only, never uploaded.
- One-shot learning: record a click-sequence demo, shuffle the layout, replay by goals.

## Architecture

| Layer | NVIDIA analogue | NOVA-1 |
|---|---|---|
| Brain | Jetson Thor | Layer 2: Pi 5 / Jetson Orin Nano + ESP32 spinal cord |
| World model | Cosmos | Predict-before-acting outcome + risk score (simulated here) |
| Foundation model | Isaac GR00T | VLA planner + one-shot learning from one demo |
| Digital twin | Isaac Sim | This web twin; behaviours pass here before touching hardware |
| Safety | Halos | **AEGIS firewall**: allow/approve/block + audit (extra) |
| Health | — | **RoboFix self-diagnosis/self-heal** (extra) |
| Memory/personality | — | Local memory, voice, face (extra) |
| Body tools | Fixed hands | **Morphing magnetic-cube tools** (extra, Layer 3) |

## Roadmap

- **Layer 1 (this build):** simulation brain + safety gate + judge-commandable dashboard,
  deployable as a static page (e.g. GitHub Pages).
- **Layer 2:** tabletop body — camera head, 4-DOF servo arm, face display, voice;
  Pi/Jetson brain, ESP32 motor control, ROS 2; AEGIS-approved commands only.
- **Layer 3:** mobile base + SLAM, morphing tool cubes, self-diagnosis on real sensors,
  long-term local memory.
- **Funding:** after Layer 1 is live and Layer 2 is demonstrated, use the live demo,
  audit/safety proof numbers and hackathon results to approach college innovation funds,
  hackathon sponsors and robotics grants.

## Honest limits

- Risk scores and predictions are rule-based simulation, not a trained world model.
- No hardware, grasping, vision or locomotion is validated yet.
- Memory is browser-local demo storage, not a production memory system.
