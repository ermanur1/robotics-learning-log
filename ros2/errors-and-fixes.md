# Errors, Fixes and Analogies

## Errors and Fixes (Master List)

| # | Error / Symptom | Cause | Fix |
|---|---|---|---|
| 1 | Extra curl error from a stray `/` during GPG key download | Copy-pasting a multi-line command with `\` continuations got mangled | Key had actually downloaded (checked with `ls -la`); paste commands as single unbroken lines |
| 2 | Repo codename showed `resolute` instead of `noble` | VM was Ubuntu 26.04, not 24.04 | Matched ROS distro to Ubuntu: 26.04 → **Lyrical** |
| 3 | `Package python3-rosdep2 is not available … no installation candidate` | Wrong package name (old Debian name) | `sudo apt install python3-rosdep` |
| 4 | `ros2: command not found` | Terminal not sourced | `source /opt/ros/lyrical/setup.bash` (and add to `~/.bashrc`) |
| 5 | `Package 'my_first_pkg' not found` on `ros2 run` | Workspace not sourced after building | `source ~/ros2_ws/install/setup.bash` |
| 6 | `AttributeError: module 'my_first_pkg.simple_subscriber' has no attribute 'main'` | `def main():` was indented inside the class | Move `def main():` to column 0 (flush left), rebuild, source |
| 7 | Red traceback ending in `KeyboardInterrupt` on `Ctrl+C` | Normal: Python prints the stack when `spin()` is interrupted | Not a bug. Optional: wrap `rclpy.spin(node)` in `try: … except KeyboardInterrupt: pass` |
| 8 | Typo `~/ros2_wc/...` | `c` vs `s` key | Caught and retyped; double-check `ws` |
| 9 | `Light` class bugs (missing `self.`, unused param, wrong call syntax, indentation) | Python class basics + plain-text typing | See [Python fundamentals](../python/python-fundamentals.md) |

**Rules of thumb learned:**
- Read the **last line** of a traceback first — it names the problem.
- Indentation decides what belongs to what in Python.
- Forgot to source? That's the first thing to check.
- If `ros2 launch` can't find the file → check the `data_files` line (typo or missing comma).

## Analogies That Helped

| Concept | Analogy |
|---|---|
| Sourcing | Unlocking a locked cupboard so the terminal can see the tools |
| Workspace / `src` / package | Shed / shelf / box |
| Class / object | Blank government ID form / a filled-out copy |
| `self` | "This particular form being filled out right now" |
| `if __name__ == "__main__"` | Launched vs. borrowed |
| `ros2 topic echo` | A portable radio tuned to one frequency |
