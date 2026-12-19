# Installing ROS 2 Lyrical Luth

## Choosing Ubuntu + ROS 2 Versions

- Started with a plan for **Ubuntu 24.04 + ROS 2 Jazzy**.
- While adding the ROS apt source, the codename showed as `resolute`, not `noble`, which meant the VM was actually **Ubuntu 26.04**.
- Briefly planned to rebuild a 24.04 VM (4–8 GB RAM, 25+ GB disk, 2+ CPU cores).
- **Final setup:** Ubuntu 26.04 "Resolute" + **ROS 2 Lyrical Luth** (LTS) in a VirtualBox VM (user `vboxuser`).

Check your Ubuntu codename:
```bash
. /etc/os-release && echo $VERSION_CODENAME
```

## Installing ROS 2 Lyrical Luth

### 5.1 Update the system
```bash
sudo apt update && sudo apt upgrade -y
```
`update` refreshes the package list; `upgrade` installs newer versions.

### 5.2 Locale
```bash
locale
sudo apt update && sudo apt install locales -y
sudo locale-gen en_US en_US.UTF-8
sudo update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8
export LANG=en_US.UTF-8
```
Makes sure the system uses UTF-8, which ROS expects.

### 5.3 Enable the universe repo
```bash
sudo apt install software-properties-common -y
sudo add-apt-repository universe
```
Some ROS dependencies live in Ubuntu's `universe` repository, which isn't on by default.

### 5.4 Add the ROS 2 apt source
```bash
sudo apt update && sudo apt install curl -y
export ROS_APT_SOURCE_VERSION=$(curl -s https://api.github.com/repos/ros-infrastructure/ros-apt-source/releases/latest | grep -F "tag_name" | awk -F\" '{print $4}')
curl -L -o /tmp/ros2-apt-source.deb "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${ROS_APT_SOURCE_VERSION}/ros2-apt-source_${ROS_APT_SOURCE_VERSION}.$(. /etc/os-release && echo $VERSION_CODENAME)_all.deb"
sudo apt install /tmp/ros2-apt-source.deb
```
- Line 2: asks GitHub for the latest release tag and stores it in a variable.
- Line 3: downloads the `.deb` that matches your Ubuntu codename.
- Line 4: installs it, which registers the ROS GPG key + repo line (what the older manual `curl | gpg` method did by hand).

### 5.5 Install ROS 2
```bash
sudo apt update
sudo apt upgrade -y
sudo apt install ros-lyrical-desktop -y
```
`ros-lyrical-desktop` = full install with RViz2, demos and GUI tools. `ros-lyrical-ros-base` = minimal, no GUI (for robot onboard computers).

### 5.6 Sourcing
```bash
source /opt/ros/lyrical/setup.bash
echo "source /opt/ros/lyrical/setup.bash" >> ~/.bashrc
```
Installing only puts files on disk. Sourcing loads ROS into the terminal (PATH + env variables). The `.bashrc` line makes every new terminal do it automatically.

### 5.7 Dev tools
```bash
sudo apt install python3-rosdep python3-colcon-common-extensions -y
sudo rosdep init
rosdep update
```
- `rosdep` installs the system dependencies a package needs.
- `colcon` builds workspaces.

### 5.8 Verify
Terminal A: `ros2 run demo_nodes_cpp talker`
Terminal B: `ros2 run demo_nodes_py listener`
If B prints what A sends, ROS 2 works.

### Exercises done (Phase 1)
1. `printenv | grep ROS` to find ROS variables created by sourcing (e.g. `ROS_DISTRO`, `ROS_VERSION`, `ROS_PYTHON_VERSION`).
2. Open a terminal without sourcing, run the talker, read the `ros2: command not found` error, fix it by sourcing.
3. Compare `ros-lyrical-desktop` vs `ros-lyrical-ros-base`: desktop for development with GUI tools; ros-base for a headless robot computer.
