# Parameters, Communication Types and Launch Files

## Parameters

Add to the publisher's `__init__`, before `create_timer`:
```python
self.declare_parameter('rate', 1.0)
rate = self.get_parameter('rate').value
self.timer = self.create_timer(1.0 / rate, self.timer_callback)
```
- `declare_parameter` — a configurable "dial" with a default.
- `get_parameter(...).value` — read the dial.
- `1.0 / rate` — converts messages/second into seconds between messages.

Change it from another terminal:
```bash
ros2 param set /simple_publisher rate 5.0
```

### Phase 2 exercises listed
1. Parameter-controlled publish rate.
2. Write a subscriber from scratch from the pub/sub mental model.
3. Kill the publisher mid-run and watch `ros2 topic list` / `ros2 topic echo`.
4. Combine publisher + subscriber in one launch file. ✅

## Node vs Topic vs Service vs Action

| Question | Use |
|---|---|
| Constantly broadcast/receive data, no reply needed | **Topic** |
| One quick answer, right now | **Service** (request → response, e.g. `AddTwoInts`) |
| Start something long, track progress, get a result | **Action** (e.g. navigation goals, arm moves) |

- **Node** = one program doing one job.
- Built hands-on: Node, Topic. Service: explained, not built (optional). Action: postponed until a project needs it.

## Launch Files

A launch file starts several nodes with one command.

### Step 1: folder + file (outer package folder, next to `setup.py`)
```bash
mkdir ~/ros2_ws/src/my_first_pkg/launch
nano ~/ros2_ws/src/my_first_pkg/launch/my_launch.launch.py
```

### Step 2: code
```python
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        Node(
            package='my_first_pkg',
            executable='simple_publisher',
            output='screen',
        ),
        Node(
            package='my_first_pkg',
            executable='simple_subscriber',
            output='screen',
        ),
    ])
```
- `generate_launch_description()` — exact name ROS looks for (like `main()`, but called by the launch system).
- `LaunchDescription([...])` — the list of things to start.
- This `Node` (from `launch_ros.actions`) is **different** from the `Node` you inherit from in node code.
- `executable` = left side of the `console_scripts` entry.
- `output='screen'` — show logs in the terminal.

### Step 3: register the launch folder in `setup.py`
At the top:
```python
import os
from glob import glob
```
In `data_files=[ ... ]`, add:
```python
(os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
```
This copies every `.launch.py` into the installed package. Done once per package.

### Step 4: build, source, launch
```bash
cd ~/ros2_ws
colcon build --packages-select my_first_pkg
source install/setup.bash
ros2 launch my_first_pkg my_launch.launch.py
```
**Result:** both nodes in one terminal, logs interleaved; one `Ctrl+C` stops both. ✅
