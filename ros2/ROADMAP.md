# ROS 2 Lyrical Luth Roadmap
### From a blank Ubuntu terminal to an RL-controlled self-balancing robot and a simple humanoid

**Stack:** Ubuntu 26.04 "Resolute" LTS + ROS 2 Lyrical Luth LTS (supported until May 2031)
**Pace:** part-time, ~2-3 months, self-study
**Style:** step-by-step, concept-before-command, exercises after every phase, two capstone projects at the end

---

## How to use this document

- Go phase by phase. Don't skip to simulation before Phase 2-3 are solid — almost everything later depends on nodes/topics/services being second nature.
- Every phase ends with a **Checkpoint**: something you must be able to *do* (not just read) before moving on.
- Every phase has **Exercises**: small, safe, standalone tasks. Do them in a scratch workspace so nothing you build here can break your real projects later.
- Commands are given exactly as you'd type them. Anything in `<angle brackets>` is a placeholder you replace.
- Where a step is a common gotcha (permissions, sourcing, env vars), it's called out explicitly — this matches how you've been learning so far.

---

## Phase 0 — Terminal & Linux Foundations
*(You've already started this — locale, apt, GPG keys, repos, `&&` `>` `>>` `|` `sudo` `tee` `curl` `$(...)`. This phase lists what's left before installation.)*

**Goal:** be comfortable enough in the terminal that install scripts stop feeling like magic.

**Still worth nailing down before Phase 1:**
1. **Filesystem navigation & permissions**: `pwd`, `cd`, `ls -la`, `mkdir -p`, `chmod`, `chown`, and *why* `sudo` is needed for some paths and not others.
2. **Environment variables**: `echo $HOME`, `export VAR=value`, the difference between a variable set in one terminal (temporary) and one written into `~/.bashrc` (persistent, loaded every new shell).
3. **Editing files in the terminal**: pick one of `nano` (easiest) or `vim` (steeper, more powerful) — you'll edit config files constantly in ROS.
4. **Background processes**: `Ctrl+C` to stop, `Ctrl+Z` + `bg` to background, `&` at the end of a command to launch detached. ROS 2 often needs multiple terminals running things simultaneously.
5. **Reading errors, not skimming them**: the last few lines of a stack trace almost always say what actually broke.

### Exercises — Phase 0
1. Create `~/sandbox`, `cd` into it, create a file `notes.txt` with `nano`, write one line, save, and `cat` it back.
2. Set a temporary variable `export GREETING="hello ros"`, echo it, open a *new* terminal tab, and confirm it's gone (proves it wasn't persistent).
3. Add `export GREETING="hello ros"` to `~/.bashrc`, run `source ~/.bashrc`, open a new tab, confirm it now persists.
4. Deliberately trigger a permissions error: `mkdir /root/test` without `sudo`, read the error message, then fix it correctly with `sudo mkdir /root/test` and clean up with `sudo rmdir /root/test`.

**Checkpoint:** You can create/edit/delete files, understand why a command needed `sudo`, and can explain the difference between `~/.bashrc` and a one-off `export`.

---

## Phase 1 — Installing Ubuntu 26.04 + ROS 2 Lyrical Luth

**Goal:** a working ROS 2 install you understand line-by-line (matches how you've been approaching it).

### 1.1 — Ubuntu 26.04 itself
- If you haven't yet: install Ubuntu 26.04 LTS "Resolute" — either bare metal, dual-boot, or a VM (VirtualBox/VMware) for now. A VM is totally fine for learning through Phase 6; only the hardware phase later needs real USB/serial access, and most VM software can pass that through too.
- After install: `sudo apt update && sudo apt upgrade -y` and reboot.

### 1.2 — Locale (you've covered this, listed for completeness)
```bash
locale  # check current
sudo apt update && sudo apt install locales -y
sudo locale-gen en_US en_US.UTF-8
sudo update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8
export LANG=en_US.UTF-8
```

### 1.3 — Enable required repositories
```bash
sudo apt install software-properties-common -y
sudo add-apt-repository universe
```
*Why:* ROS 2 packages and some of their dependencies live in Ubuntu's `universe` repo, which isn't enabled by default.

### 1.4 — Add the ROS 2 apt source (key + repo)
ROS 2 now ships a small helper package (`ros-apt-source`) that installs the correct signing key and repo line for you — this replaces the old manual `curl | gpg` dance you were dissecting, but conceptually it's doing the exact same thing under the hood, so what you already learned still applies.

```bash
sudo apt update && sudo apt install curl -y

export ROS_APT_SOURCE_VERSION=$(curl -s https://api.github.com/repos/ros-infrastructure/ros-apt-source/releases/latest | grep -F "tag_name" | awk -F\" '{print $4}')

curl -L -o /tmp/ros2-apt-source.deb "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${ROS_APT_SOURCE_VERSION}/ros2-apt-source_${ROS_APT_SOURCE_VERSION}.$(. /etc/os-release && echo $VERSION_CODENAME)_all.deb"

sudo apt install /tmp/ros2-apt-source.deb
```
**Line-by-line, since that's how you like to learn:**
- `$(curl -s ... | grep ... | awk ...)` — command substitution: run the inner command, capture its output as text, drop it into the outer command. Here it fetches GitHub's API, greps the JSON for the `"tag_name"` field, and `awk` slices out just the version string between quotes.
- `. /etc/os-release && echo $VERSION_CODENAME` — sources the file that defines your Ubuntu version, then prints the codename (`resolute` for 26.04). Sourcing (`.`) loads variables into your *current* shell instead of running the file as a subprocess.
- `sudo apt install /tmp/ros2-apt-source.deb` — installs a `.deb` package directly from disk, exactly like `apt install <name>` but for a local file. This one package registers both the GPG key and the sources.list entry — the two things you were manually building before.

### 1.5 — Install ROS 2 Lyrical Luth
```bash
sudo apt update
sudo apt upgrade -y
sudo apt install ros-lyrical-desktop -y
```
`ros-lyrical-desktop` is the "batteries included" meta-package: core ROS 2, RViz2, demos, and common tools. There's also `ros-lyrical-ros-base` (no GUI tools, for headless/robot-side installs) — good to know for later when you deploy to a real robot's onboard computer.

### 1.6 — Environment setup (sourcing)
```bash
source /opt/ros/lyrical/setup.bash
echo "source /opt/ros/lyrical/setup.bash" >> ~/.bashrc
```
*Why this matters:* installing ROS 2 just puts files on disk — it doesn't put `ros2` on your `PATH` or set the environment variables ROS tools need. `source`-ing `setup.bash` injects all of that into your current shell. Adding it to `.bashrc` means every new terminal does this automatically. Forgetting to source is the single most common "why doesn't `ros2` work" problem beginners hit.

### 1.7 — Install dev tools and rosdep
```bash
sudo apt install python3-rosdep python3-colcon-common-extensions -y
sudo rosdep init
rosdep update
```
*Gotcha:* on Ubuntu 20.04+ (including your 26.04) the correct package is `python3-rosdep`, not `python3-rosdep2` — the `2` suffix is an older/Debian-only name that apt will reject with "no installation candidate."


- `rosdep` is a dependency resolver: given a package's declared dependencies, it figures out and installs the right system packages for your distro.
- `colcon` is the build tool you'll use to compile every workspace you create from here on.

### 1.8 — Verify the install
Open **two** terminals (remember Phase 0, background/multiple shells).

Terminal A:
```bash
ros2 run demo_nodes_cpp talker
```
Terminal B:
```bash
ros2 run demo_nodes_py listener
```
If B starts printing messages that A is sending, ROS 2 is correctly installed and two independent programs are communicating — this is literally the whole point of ROS.

### Exercises — Phase 1
1. Run `printenv | grep ROS` and identify at least 3 ROS-related environment variables that sourcing `setup.bash` created.
2. Deliberately open a fresh terminal *without* sourcing (comment out the `.bashrc` line temporarily), try `ros2 run demo_nodes_cpp talker`, read the error, then fix it.
3. Look up the difference between `ros-lyrical-desktop` and `ros-lyrical-ros-base` and write one sentence on when you'd use each.

**Checkpoint:** talker/listener demo works across two terminals, and you can explain what "sourcing" actually does without looking it up.

---

## Phase 2 — ROS 2 Core Concepts

**Goal:** understand nodes, topics, services, actions, and parameters well enough to build your own.

### 2.1 — The mental model
ROS 2 is not one program — it's a way for many small, independent programs (**nodes**) to talk to each other without knowing about each other directly.
- **Topics**: many-to-many, fire-and-forget streaming data (e.g. a camera constantly publishing images). Pub/sub pattern.
- **Services**: one-to-one, request → response, blocking (e.g. "recompute this once"). Like a function call over the network.
- **Actions**: like services but for long-running tasks with progress feedback and the ability to cancel (e.g. "navigate to this point").
- **Parameters**: per-node configuration values, settable at launch or at runtime.

### 2.2 — Explore with the CLI (no code yet)
```bash
ros2 node list
ros2 topic list
ros2 topic echo /topic_name
ros2 topic info /topic_name
ros2 service list
ros2 param list
```
Run these while the talker/listener demo from Phase 1 is running — poke around and see what each command reveals about the running system.

### 2.3 — Workspaces & packages
A **workspace** is just a folder with a specific structure that `colcon` knows how to build. A **package** is the smallest unit of ROS code you write/reuse.

```bash
mkdir -p ~/ros2_ws/src
cd ~/ros2_ws
colcon build
source install/setup.bash
```
Building an empty workspace won't do much yet, but it establishes the folder structure: `src/` (your code), `build/` (intermediate), `install/` (what you actually source), `log/`.

### 2.4 — Your first package (Python)
```bash
cd ~/ros2_ws/src
ros2 pkg create --build-type ament_python my_first_pkg --dependencies rclpy
```
This scaffolds a package with a `package.xml` (metadata + dependencies) and `setup.py` (build config). Inside `my_first_pkg/my_first_pkg/`, you'll write your node code.

**Minimal publisher node** (`my_first_pkg/my_first_pkg/simple_publisher.py`):
```python
import rclpy
from rclpy.node import Node
from std_msgs.msg import String

class SimplePublisher(Node):
    def __init__(self):
        super().__init__('simple_publisher')
        self.publisher_ = self.create_publisher(String, 'my_topic', 10)
        self.timer = self.create_timer(1.0, self.timer_callback)
        self.count = 0

    def timer_callback(self):
        msg = String()
        msg.data = f'hello #{self.count}'
        self.publisher_.publish(msg)
        self.get_logger().info(f'Publishing: "{msg.data}"')
        self.count += 1

def main():
    rclpy.init()
    node = SimplePublisher()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
```
Register it as an executable in `setup.py`'s `entry_points`, then:
```bash
cd ~/ros2_ws
colcon build --packages-select my_first_pkg
source install/setup.bash
ros2 run my_first_pkg simple_publisher
```
In another terminal: `ros2 topic echo /my_topic` to see it flowing.

### 2.5 — Subscriber, service, and launch files
- Write a subscriber node that listens to `/my_topic` and logs what it receives.
- Try a simple service (`example_interfaces/srv/AddTwoInts` is the standard tutorial example — search "ROS 2 write a simple service and client" in the official docs for the exact template).
- Write a **launch file** (Python-based, `my_launch.launch.py`) that starts your publisher and subscriber together with one command instead of two terminals.

### Exercises — Phase 2
1. Modify the publisher to publish a custom message rate via a parameter (`self.declare_parameter('rate', 1.0)`), and change it live with `ros2 param set`.
2. Write a subscriber for `/my_topic` from scratch without copying — just from the mental model of pub/sub.
3. Kill the publisher mid-run and observe what `ros2 topic list` and `ros2 topic echo` show — build intuition for what "alive" vs "no publisher" looks like.
4. Combine publisher + subscriber into one launch file.

**Checkpoint:** you can write a publisher and subscriber from a blank file without a tutorial open, and explain when you'd reach for a topic vs. a service vs. an action.

---

## Phase 3 — Visualization & Robot Description: RViz2, TF2, URDF/XACRO

**Goal:** be able to describe a robot's physical structure and see it (and its sensor data) visually.

### 3.1 — RViz2
RViz2 is ROS's 3D visualizer — it doesn't run your robot, it just *shows* what's happening: sensor data, coordinate frames, planned paths, etc.
```bash
rviz2
```
Explore adding a display (e.g. TF) while nodes are running, so you see it's live, not a static viewer.

### 3.2 — TF2 (coordinate transforms)
Every part of a real robot (base, wheels, camera, arm joints) has its own coordinate frame, and TF2 is the system that tracks how they all relate to each other in real time. This becomes essential the moment you have more than one physical part.
```bash
ros2 run tf2_tools view_frames
ros2 run tf2_ros tf2_echo <frame1> <frame2>
```

### 3.3 — URDF / XACRO
**URDF** (Unified Robot Description Format) is an XML format describing a robot's links (rigid parts) and joints (connections) — geometry, mass, and how things move relative to each other. **XACRO** is a macro layer on top of URDF so you're not copy-pasting XML for every wheel.

Start with the simplest possible robot: a box on wheels.
- Define a `base_link`, two wheel `link`s, and continuous `joint`s connecting them.
- Load it with `robot_state_publisher` and view it in RViz2.

### Exercises — Phase 3
1. Build a URDF for a simple 2-wheeled differential-drive robot (box chassis + 2 cylinder wheels + a caster).
2. Visualize it in RViz2 via `robot_state_publisher` and confirm the TF tree matches your joints (`view_frames`).
3. Convert the URDF to XACRO and parameterize one dimension (e.g. wheel radius) so it's not hardcoded.

**Checkpoint:** you have a URDF/XACRO of a simple mobile robot rendering correctly in RViz2, and can read a TF tree diagram.

---

## Phase 4 — Simulation: Gazebo + ros2_control

**Goal:** make your URDF robot actually move — in physics simulation, not just visualization.

### 4.1 — Install Gazebo integration
```bash
sudo apt install ros-lyrical-ros-gz -y
```
This pulls in the Gazebo version matched to Lyrical Luth automatically, plus the `ros_gz` bridge packages that let ROS 2 topics talk to the simulator.

### 4.2 — Spawn your robot in Gazebo
- Add Gazebo-specific tags (`<gazebo>` blocks, plugins) to your XACRO from Phase 3.
- Launch an empty Gazebo world, then spawn your robot into it via a launch file.
- Bridge `/cmd_vel` (velocity commands) and odometry topics between ROS 2 and Gazebo using `ros_gz_bridge`.

### 4.3 — ros2_control
`ros2_control` is the standard framework for controlling joints (wheels, arm motors) uniformly whether you're in simulation or on real hardware — you write the controller once. Set up a basic **diff_drive_controller** for your 2-wheeled robot so you can drive it with `/cmd_vel`.

### Exercises — Phase 4
1. Drive your robot in Gazebo using `ros2 run teleop_twist_keyboard teleop_twist_keyboard`.
2. Add a simple LIDAR or camera sensor plugin to your URDF and view its data live in RViz2 while the robot drives.
3. Deliberately misconfigure the diff_drive_controller (wrong wheel separation) and observe how the robot's actual motion diverges from commanded motion — good intuition-builder for calibration later.

**Checkpoint:** a URDF robot you built yourself drives around in Gazebo, responds to `/cmd_vel`, and publishes at least one sensor topic you can see in RViz2.

---

## Phase 5 — Higher-Level Stacks: Nav2, SLAM, MoveIt2

**Goal:** know what exists and roughly how it fits together — deep mastery isn't required before your capstones, but you'll draw on Nav2 concepts for the balancing/humanoid projects.

- **SLAM Toolbox** — builds a map of an unknown environment while simultaneously tracking the robot's position in it.
- **Nav2** — the full autonomous navigation stack: given a map and a goal pose, plans a path and drives there while avoiding obstacles.
- **MoveIt2** — the manipulation equivalent of Nav2, for robot arms: motion planning, collision checking, inverse kinematics.

### Exercises — Phase 5
1. Run SLAM Toolbox on your Gazebo robot in a simple world and drive it around manually to build a map.
2. Load that map into Nav2 and send one navigation goal via RViz2's "2D Goal Pose" tool.
3. Skim MoveIt2's official quickstart just enough to understand the concepts — you won't need it for the two capstones below, but it's the natural next stack once you add an arm to anything.

**Checkpoint:** you've generated one map with SLAM Toolbox and successfully sent one Nav2 goal, even if imperfectly.

---

## Phase 6 — Reinforcement Learning Foundations for Robotics

**Goal:** get comfortable with RL concepts and tooling *before* wiring it into ROS — debugging RL and debugging ROS at the same time is painful otherwise.

### 6.1 — Core RL concepts (conceptual, not math-heavy to start)
- **Agent, environment, state, action, reward, policy** — the vocabulary you'll see everywhere.
- **Episode** — one run from start to termination (robot falls over, goal reached, timeout).
- The core loop: agent observes state → picks action → environment returns new state + reward → repeat.

### 6.2 — Tooling
```bash
python3 -m venv ~/rl_env
source ~/rl_env/bin/activate
pip install gymnasium stable-baselines3
```
- **Gymnasium**: the standard interface for RL environments (`reset()`, `step()`, `observation_space`, `action_space`). Almost every RL library expects this interface.
- **Stable-Baselines3**: solid, well-documented implementations of standard algorithms (PPO, SAC, etc.) so you're not writing an RL algorithm from scratch.

### 6.3 — Train something trivial first
Before touching a robot: train PPO on Gymnasium's built-in `CartPole-v1` — this *is* a simplified 1D version of the self-balancing problem you're about to tackle, so it's not a detour, it's a rehearsal.
```python
from stable_baselines3 import PPO
import gymnasium as gym

env = gym.make("CartPole-v1")
model = PPO("MlpPolicy", env, verbose=1)
model.learn(total_timesteps=50_000)
```

### 6.4 — Bridging RL and ROS/Gazebo
The general pattern you'll use for both capstones:
1. Wrap your Gazebo robot as a **custom Gymnasium environment**: `step()` publishes an action (e.g. wheel torque) to ROS, waits for the next sim state, computes a reward, returns the observation.
2. Train the policy **offline** using this wrapped environment (this can be slow — real-time Gazebo physics is much slower than a native simulator like MuJoCo or PyBullet; many people prototype physics in a lighter simulator first, then port to Gazebo).
3. Once trained, load the policy into a normal ROS 2 node that subscribes to sensor state and publishes actions at inference time — at that point it behaves like any other controller node.

### Exercises — Phase 6
1. Get CartPole-v1 training and confirm the reward climbing over time (plot it, don't just trust a log).
2. Swap the algorithm from PPO to SAC on the same CartPole problem and compare.
3. Write (on paper or in a doc, not code yet) what your **observation space**, **action space**, and **reward function** would be for a self-balancing 2-wheeled robot. This design step matters more than people expect.

**Checkpoint:** you can explain the RL loop out loud, have trained CartPole successfully, and have a written draft of an observation/action/reward design for your own robot.

---

## Phase 7 — MuJoCo: Fast Physics for RL Training

**Goal:** learn MuJoCo on its own, separate from ROS, so you have a fast training loop ready before the capstones need it.

### 7.1 — What MuJoCo actually is
MuJoCo (**Mu**lti-**Jo**int dynamics with **Co**ntact) is a physics engine — not a robotics framework, not connected to ROS at all. It simulates rigid bodies, joints, and contacts (things touching/colliding), and it's built for speed: it can run thousands of simulated steps per second, which is exactly what RL needs since training usually means running an environment tens of thousands of times.

Think of the split this way:
- **Gazebo** = a robot's whole simulated world (sensors, plugins, ROS topics, realistic-looking robot systems) — closer to "digital twin."
- **MuJoCo** = raw, fast physics math (bodies, joints, contacts, forces) with a Python API — closer to "the engine under the hood," no robot-systems layer on top unless you build one.

You will **not** use `ros2` commands at all in this phase. That's intentional — it isolates RL training from ROS so you can debug one thing at a time.

### 7.2 — Install
```bash
python3 -m venv ~/rl_env   # reuse the one from Phase 6 if you still have it
source ~/rl_env/bin/activate
pip install mujoco gymnasium
```
`mujoco` is the official Python bindings package (DeepMind/Google maintain it, and it's free and open-source since 2022 — no license key needed, unlike years ago).

### 7.3 — MuJoCo's own description format: MJCF
Just like ROS has URDF/XACRO to describe a robot, MuJoCo has its own XML format called **MJCF** (`.xml` files, sometimes literally called "MJCF files"). It looks similar in spirit to URDF — bodies, joints, geoms (collision/visual shapes) — but the tags and structure are different, and it has physics-tuning options URDF doesn't (solver settings, contact parameters, etc.).

Good news: you don't need to hand-write one from scratch to learn. MuJoCo ships built-in example models.

```python
import mujoco
import mujoco.viewer

model = mujoco.MjModel.from_xml_path("/path/to/some_model.xml")
data = mujoco.MjData(model)

with mujoco.viewer.launch_passive(model, data) as viewer:
    while viewer.is_running():
        mujoco.mj_step(model, data)
        viewer.sync()
```
This alone — no RL yet — opens an interactive 3D window where you can watch a model fall under gravity. That's the MuJoCo equivalent of your Phase 3/4 "does it fall over correctly" sanity check.

### 7.4 — Gymnasium's built-in MuJoCo environments
Gymnasium (which you already installed in Phase 6) ships several classic MuJoCo-based RL benchmarks — this is the fastest way to get hands-on before building anything custom:
```python
import gymnasium as gym
env = gym.make("InvertedPendulum-v5", render_mode="human")
```
`InvertedPendulum-v5` is *directly relevant* — it's a MuJoCo version of the exact balancing problem in Project A, just without wheels. There's also `HalfCheetah-v5`, `Humanoid-v5`, and others — `Humanoid-v5` is worth peeking at as a preview of what Project B is aiming toward, at research scale.

### 7.5 — Train PPO on the MuJoCo InvertedPendulum
Same Stable-Baselines3 workflow as CartPole in Phase 6, just a different (and physically richer) environment:
```python
from stable_baselines3 import PPO
import gymnasium as gym

env = gym.make("InvertedPendulum-v5")
model = PPO("MlpPolicy", env, verbose=1)
model.learn(total_timesteps=100_000)
model.save("inverted_pendulum_ppo")
```
Watch the trained policy run with `render_mode="human"` afterward — seeing a physically-simulated (not toy 2D) pendulum balance itself is the real payoff of this phase.

### 7.6 — Where MuJoCo fits into your two capstones
This is the piece that ties back to what you asked about:
1. **Design and debug your custom environment in MuJoCo first** — write your own MJCF for a simplified version of your robot (2-wheeled balancer, or the biped), wrap it as a Gymnasium environment, and train there. It's fast, so you can iterate on your reward function in minutes, not hours.
2. **Once the policy actually works in MuJoCo**, rebuild the same robot as a URDF/XACRO for Gazebo (Phases 3-4), and either fine-tune the policy there or deploy it directly as a ROS 2 node reading real topic data.
3. MuJoCo never touches ROS directly — it's a separate tool you use *before* Phases 8/9, not instead of them.

### Exercises — Phase 7
1. Load and view `InvertedPendulum-v5` with random actions (no training) — watch it flail and fall, so you have a "before" baseline.
2. Train PPO on `InvertedPendulum-v5` to convergence and confirm the reward curve climbs, same as you did for CartPole.
3. Open one of MuJoCo's example MJCF files in a text editor and find the `<body>`, `<joint>`, and `<geom>` tags — compare them mentally to the `<link>`/`<joint>` structure you already know from URDF. You don't need to master MJCF syntax yet, just recognize the parallel structure.
4. Time 10,000 steps in MuJoCo vs. roughly-equivalent time in Gazebo (rough estimate is fine) — this is the speed difference that makes MuJoCo worth using for training.

**Checkpoint:** you've trained a policy on a MuJoCo-native environment (not Gazebo, not ROS) and can explain in your own words why MuJoCo is used for training while Gazebo/ROS is used for deployment.

---

## Phase 8 — Capstone Project A: Self-Balancing Robot with RL

**Goal:** a 2-wheeled inverted-pendulum robot that learns to balance itself, first in simulation, deployable to real hardware later.

### 8.1 — Build the sim robot
- Extend your Phase 3/4 URDF into an inverted-pendulum-on-wheels: tall, narrow chassis, low-friction wheel joints, an IMU sensor on the chassis (you'll need this — balance depends on tilt angle and angular velocity).
- Confirm in Gazebo that it *can* fall over under gravity with no control input — a broken "does nothing" robot that doesn't fall isn't a valid physics setup.

### 8.2 — Define the RL problem
- **Observation space**: chassis pitch angle, pitch angular velocity, wheel velocity (from IMU + odometry topics).
- **Action space**: wheel torque or velocity command (continuous, or discretized left/right/none to start simpler).
- **Reward**: something like `+1` per timestep upright, large negative penalty on falling past a pitch threshold, small penalty for high torque (encourages smooth control, not jittery bang-bang).
- **Episode termination**: pitch exceeds some angle, or a fixed max timestep.

### 8.3 — Build the Gym wrapper around your ROS/Gazebo setup
- `reset()`: reset the Gazebo simulation to upright + small random perturbation (randomizing initial tilt slightly makes the learned policy more robust, not just memorized for one starting condition).
- `step(action)`: publish action to `/cmd_vel` or a torque topic, step sim forward, read IMU+odom, compute reward, return observation.

*Tip:* if real-time Gazebo training is too slow, prototype the *physics and reward design* in PyBullet or Gymnasium's own inverted-pendulum variants first, get the RL side working there, and only port to Gazebo/ROS once the reward function is proven — this isn't cheating, it's standard practice.

### 8.4 — Train and evaluate
- Train PPO or SAC on your wrapped environment.
- Plot reward over episodes — you should see it climb from "falls immediately" to "stays up for the full episode."
- Save the trained policy.

### 8.5 — Deploy as a ROS 2 node
- Write a `balance_controller` node that loads the trained policy, subscribes to IMU/odom, and publishes wheel commands at inference time — no more training, just the frozen policy running as a normal controller.

### Exercises — Project A
1. Try both a discrete and continuous action space and compare training stability.
2. Add sensor noise to the observation during training (simulate imperfect IMU readings) and see if the policy becomes more robust to it — this matters a lot if you ever move to real hardware.
3. Deliberately break the reward function (e.g. remove the falling penalty) and observe the degenerate behavior that results — a good way to build reward-design intuition.

**Checkpoint:** a trained policy keeps your simulated robot upright for a full episode, running as an actual ROS 2 node reading real topic data, not a hardcoded script.

---

## Phase 9 — Capstone Project B: Simple Humanoid Balancing/Walking with RL

**Goal:** apply the same RL-in-ROS pattern to a much higher-dimensional problem — a simplified biped.

**Scope it down deliberately.** A full walking humanoid is a research-grade problem — start with **standing balance**, then **weight shifting**, and only then attempt a few steps. Don't aim for "humanoid robot" in the sci-fi sense; aim for "a simulated biped that doesn't fall over," which is already a real achievement.

### 9.1 — Build a minimal biped
- URDF: torso + 2 legs, each leg with hip, knee, ankle joints (start with 2-3 joints per leg, not a full 20+ DOF humanoid — every joint you add multiplies training difficulty).
- Use `ros2_control` joint position or effort controllers per joint.

### 9.2 — RL problem definition
- **Observation space**: joint angles + angular velocities for every joint, torso orientation (IMU), maybe foot contact sensors.
- **Action space**: target joint angles or torques for each controllable joint (this is meaningfully higher-dimensional than Project A — expect training to take longer and be less stable).
- **Reward**: staying upright, torso height near target, forward progress (once you get to walking), penalty for excessive joint torque or falling.
- Start reward-shaping simple (just "stay upright") before adding "walk forward" — layer complexity in.

### 9.3 — Train in stages
1. **Standing balance** only — no forward-progress reward yet, just don't fall.
2. **Small perturbation recovery** — apply small random pushes during training so the policy learns to recover, not just stand rigidly.
3. **Forward locomotion** — only once standing is solid, add a small forward-velocity reward term.

*Strongly consider* prototyping this one in a faster/lighter physics engine (PyBullet, MuJoCo, or Isaac Sim/Isaac Lab if you have decent hardware) before porting to Gazebo — high-DOF RL training in real-time Gazebo can be extremely slow, and this is exactly where that limitation bites hardest.

### 9.4 — Deploy
Same pattern as Project A: frozen trained policy loaded into a `humanoid_balance_controller` ROS 2 node, subscribing to joint states + IMU, publishing joint commands.

### Exercises — Project B
1. Train standing balance only, and get it working reliably before touching locomotion — resist the urge to add walking reward too early.
2. Compare training with vs. without random push perturbations during training — measure recovery robustness afterward with a fixed test push.
3. Once standing is solid, add the forward-velocity term and watch how the policy's behavior qualitatively changes (and how much longer it takes to converge).

**Checkpoint:** simulated biped stands stably under random pushes; bonus checkpoint if it manages a few forward steps.

---

## Appendix

### Quick command cheat sheet
```bash
ros2 node list / info <node>
ros2 topic list / echo <topic> / info <topic> / hz <topic>
ros2 service list / call <service> <type> "<args>"
ros2 param list / get <node> <param> / set <node> <param> <value>
ros2 launch <package> <file>.launch.py
colcon build --packages-select <pkg>
source install/setup.bash   # every new terminal, every workspace
```

### Common gotchas (matches your "why isn't this working" style)
- **Forgot to source** `install/setup.bash` after a build — `ros2 run` won't find your new package. This is 80% of "it worked yesterday" bugs.
- **`sudo echo "..." > file` fails** — the redirection `>` happens in your *unprivileged* shell before `sudo` ever runs `echo`; use `echo "..." | sudo tee file` instead (you've already flagged this one).
- **Two terminals, two different sourced workspaces** — if terminal A only sourced `/opt/ros/lyrical/setup.bash` and terminal B also sourced your `ros2_ws`, they can disagree about what packages exist. Keep your `.bashrc` sourcing consistent.
- **Gazebo running slow** — real-time physics simulation is CPU/GPU heavy; this is normal, and part of why RL training often prototypes in lighter engines first.

### Where to go next after this roadmap
- Real hardware bring-up (microcontroller communication, `micro-ROS`, motor drivers) — a natural Phase 10 once Projects A/B work in simulation.
- MoveIt2 in depth, if you add an arm to anything.
- Multi-robot systems and namespacing.
- Isaac Lab / Isaac Sim if you want GPU-accelerated, much faster RL training for higher-DOF problems like Project B.

---

*Work through this at your own pace — pause at any phase to go deeper before moving on, the same way you paused before running the install script blindly. Ready to start Phase 1 whenever you are.*
