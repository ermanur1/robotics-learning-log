# Workspaces, Packages, Publisher and Subscriber

## Workspaces and Packages

**Analogy:** workspace = shed, `src/` = shelf, package = box on the shelf.

### Create a workspace
```bash
mkdir -p ~/ros2_ws/src
cd ~/ros2_ws
colcon build
source install/setup.bash
```
After building, the workspace has:
- `src/` — your code
- `build/` — temporary build files (don't touch)
- `install/` — the usable output (this is what you source)
- `log/` — build logs

`/opt/ros/lyrical/setup.bash` loads base ROS; `~/ros2_ws/install/setup.bash` loads **your** packages on top.

### Create a package
```bash
cd ~/ros2_ws/src
ros2 pkg create --build-type ament_python my_first_pkg --dependencies rclpy
```
- `--build-type ament_python` — a Python package
- `--dependencies rclpy` — it needs the ROS Python library
- Creates `package.xml` (metadata + dependencies) and `setup.py` (build config).
- Your node code goes in the **inner** folder: `my_first_pkg/my_first_pkg/`.

### Registering a node (`setup.py`)
```python
entry_points={
    'console_scripts': [
        'simple_publisher = my_first_pkg.simple_publisher:main',
        'simple_subscriber = my_first_pkg.simple_subscriber:main',
    ],
},
```
Left of `=` is the name you use in `ros2 run`; right side means "file `simple_publisher.py`, function `main`".

### Workflow notes
- `console_scripts` is per package, not one global list.
- Edit `setup.py` only when adding a **new** node file. New dependencies go in `package.xml`.
- New unrelated projects = new package with `ros2 pkg create` inside the same `~/ros2_ws`.

### The repeating cycle
```
edit code → colcon build → source install/setup.bash → ros2 run
```
```bash
cd ~/ros2_ws
colcon build --packages-select my_first_pkg
source install/setup.bash
ros2 run my_first_pkg simple_publisher
```
`--packages-select` builds just one package (faster).

## Publisher Node

File: `~/ros2_ws/src/my_first_pkg/my_first_pkg/simple_publisher.py`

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

| Line | Meaning |
|---|---|
| `import rclpy` | ROS 2 Python toolkit |
| `from rclpy.node import Node` | Blueprint for "something that talks to ROS" |
| `from std_msgs.msg import String` | Message type: plain text |
| `class SimplePublisher(Node)` | My node, built on top of `Node` (inheritance) |
| `super().__init__('simple_publisher')` | Set up the Node part and give it a name |
| `create_publisher(String, 'my_topic', 10)` | Send `String` messages on `my_topic`; queue of 10 |
| `create_timer(1.0, self.timer_callback)` | Call `timer_callback` every 1 second |
| `msg = String()` / `msg.data = ...` | Make an empty message "envelope," fill it |
| `publish(msg)` | Send it |
| `get_logger().info(...)` | Print a log line |
| `rclpy.init()` | Start ROS |
| `rclpy.spin(node)` | Keep the node alive until stopped |
| `destroy_node()` / `shutdown()` | Clean up |

## Subscriber Node

File: `~/ros2_ws/src/my_first_pkg/my_first_pkg/simple_subscriber.py`

```python
import rclpy
from rclpy.node import Node
from std_msgs.msg import String

class SimpleSubscriber(Node):
    def __init__(self):
        super().__init__('simple_subscriber')
        self.subscription = self.create_subscription(
            String, 'my_topic', self.listener_callback, 10)

    def listener_callback(self, msg):
        self.get_logger().info(f'I heard: "{msg.data}"')

def main():
    rclpy.init()
    node = SimpleSubscriber()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
```

- `create_subscription(String, 'my_topic', self.listener_callback, 10)` — listen on `my_topic`, call `listener_callback` for each message.
- Topic name and message type must match the publisher.

**Result:** publisher printed `hello #146 … #162`, subscriber printed the same lines. They talked correctly.

## ROS 2 CLI Exploration Tools

| Command | What it does |
|---|---|
| `ros2 run <pkg> <executable>` | Run one program from a package |
| `ros2 node list` | Show running nodes |
| `ros2 topic list` | Show active topics |
| `ros2 topic echo /my_topic` | Turn the terminal into a temporary listener for a topic (no code needed) |
| `ros2 topic info /my_topic` | Topic details (type, publisher/subscriber count) |
| `ros2 param list` | Show a node's parameters |
| `ros2 param set /node param value` | Change a parameter live |
| `ros2 launch <pkg> <file>` | Start a launch file |
