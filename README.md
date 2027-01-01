# NOVA-1 · Humanoid robotics simulation

**[V3.0.4 · Teach and replay two transfer paths](unreal/Lab11/Teaching304.md)**

**[V3.0.3 · English pickup orders](unreal/Lab11/Orders303.md)**

**[V3.0.2 · Two-object sorting in Unreal](unreal/Lab11/Sorting302.md)**

**[V3.0.1 · Recovery reliability and live timing](unreal/Lab11/Reliability301.md)**

**[V3.0 · Unified simulation research release](unreal/Lab11/Research30.md)**

[Physical roadmap and tabletop design](hardware/README.md) · V3.1–V3.5 physical trials pending · V4.0 physical humanoid pending.

[Earlier live Unreal recovery lab and controls](unreal/Lab11/V4.0.md)

**[V2.9 · Recover a dropped cube](unreal/Lab11/V2.9.md)**

**[V2.8 · Resume an interrupted arm task](unreal/Lab11/V2.8.md)**

**[V2.7 · Push and floor recovery experiments](unreal/Lab11/V2.7.md)**

**[V2.6 · Continuous Unreal Editor carry replay](unreal/Lab11/V2.6.md)**

**[V2.5 · Recovery and loaded crossings](unreal/Lab11/V2.5.md)**

**[V2.4 · Recover and walk](unreal/Lab11/V2.4.md)**

**[V2.3 · Lateral standing recovery](unreal/Lab11/V2.3.md)**

**[V2.2 · Adaptive walking recovery and verified sorting](unreal/Lab11/V2.2.md)**

**[V2.1 · Learned walking and English-directed sorting](unreal/Lab11/V2.1.md)**

![Live biped approach in Unreal](unreal/Lab11/Evidence/V21/stride21.png)

The same table supports two pickup orders. Compare [cylinder first](unreal/Lab11/Evidence/V21/blue.png) and [cube first](unreal/Lab11/Evidence/V21/red.png). NOVA-1 uses its own learned walking controller and local Qwen3-VL checks. No Figure software is included.

    bash unreal/Lab11/Run21.command "Move the blue cylinder then the red cube"

**[V2.0 · Unified Unreal mission](unreal/Lab11/V2.0.md)**

Recover from a push, wait for a moving barrier, walk to the workbench and sort two objects in one Unreal session. The HUD shows the current stage and camera scan count.

![NOVA-1 during a safety hold](unreal/Lab11/Evidence/V20/hold20.png)

On the configured Mac, run this command from the repository root.

    bash unreal/Lab11/Run20.command demo

[Mission evidence](unreal/Lab11/Evidence/V20/) · [Controller and simulation limits](unreal/Lab11/V2.0.md#boundaries)

**[V1.19 · RGB workcell and wider balance variant](unreal/Lab11/V1.19.md)** — Run two contact-based placements in Unreal or reproduce the original 129.78 N push with a wider pelvis. On the configured Mac run `bash unreal/Lab11/Run19.command all` from the repository root.

**[V1.16 · Live Unreal balance](unreal/Lab11/V1.16.md)** — An eight-joint MuJoCo biped drives the Unreal robot during a push. Includes paired tests, measured recoveries and a recorded failure.

**[V1.15 · Integrated Unreal benchmark](unreal/Lab11/V1.15.md)** — Teach a sphere and cube retrieval, then replay it on a rearranged table. Includes local vision, a PPO ankle forecast, moving-barrier prediction, fault recovery and measured results.

**[V1.9 · Local vision in Unreal](unreal/Lab11/Vision.md)** — An optional Qwen3-VL check compares simulated depth silhouettes with the planned pickup station before approach. Includes two recorded retrievals and limitations.

**[V1.6 · English retrieval](unreal/Lab11/)** — In Unreal, request one of three objects by text. A depth camera identifies the shape, selects a reach target and monitors a moving barrier. [Verified mission events](unreal/Lab11/Evidence/language.log) include both arms and a pause during approach.

**[V1.5 · Reactive walking](rl/adaptive/)** — In paired MuJoCo trials the biped passed 87/100 moving crossings, 76/100 raised-pad courses and 86/100 push tests. Two runs entered the crossing exclusion zone. See the module for the benchmark and viewer.

**[V1.4 · Forward walking](rl/walking/)** — On flat ground, the optimised MuJoCo gait passed 95/100 four-second trials and 82/100 ten-second trials in the reference benchmark. Includes a live viewer and reproducible gait search.

**[V1.3 · Free-standing balance](rl/biped/)** — An eight-joint MuJoCo biped uses foot contact and a floating base. Three PPO policies and a conventional controller were evaluated on paired push trials. All held 98/100 standard trials. Strong-push recovery ranged from 40 to 44/100 for PPO plus feedback, versus 42/100 for feedback alone.

**[V1.2 · Reinforcement learning](rl/standing/)** — A separate MuJoCo ankle-balance experiment compares PPO with conventional feedback. Both held 100/100 standard trials and 71/100 stronger disturbances. The Unreal demo still uses scripted gait control.

**Lab 11 · Unreal Engine 5.9** — A simulated humanoid scans a workcell, chooses a path around a barrier, picks up a bottle and walks backwards to its starting position.

![NOVA-1 approaching the workcell along the raised walkway](unreal/Lab11/Evidence/walk32.png)

[Run the Unreal project](unreal/Lab11/) · [Mission events](unreal/Lab11/Evidence/fetch.log)

## What changed when the barrier moved?

| Barrier position | Observed decision | Outcome |
| --- | --- | --- |
| Centre | Block | Stopped before walking |
| −15 cm | +24 cm lateral offset | Returned with bottle |
| +15 cm | −24 cm lateral offset | Returned with bottle |

| Pickup | Return |
| --- | --- |
| ![Bottle in the gripper at the table](unreal/Lab11/Evidence/grasp.png) | ![Robot holding the bottle at the start](unreal/Lab11/Evidence/returned.png) |

Both recorded returns ended within 0.5 cm of the expected simulated bottle position. To check the recorded events from the repository root, run

```sh
cd unreal/Lab11
python3 Tools/verify_fetch.py Evidence/fetch.log
```

The overhead depth camera sees selected props. The detector uses known heights and a calibrated pickup area. The planner picks from preset offsets after one scan. Walking and grasping are kinematic. These three cases do not establish dynamic balance, collision safety or real-world performance.

## Dynamic obstacle follow-up

V2.0 uses repeated depth checks and pauses at the scripted gate. Future tests should measure clearance, missed stops and unnecessary stops on unfamiliar trajectories.
