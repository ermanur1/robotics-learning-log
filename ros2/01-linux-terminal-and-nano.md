# Linux Terminal and nano

## Linux Terminal Foundations

### Shell operators

| Operator | Meaning | Example |
|---|---|---|
| `&&` | Run the second command **only if** the first succeeded | `sudo apt update && sudo apt upgrade -y` |
| `>` | Write output into a file, **erasing** what was there | `echo "hi" > notes.txt` |
| `>>` | **Append** output to the end of a file | `echo "more" >> notes.txt` |
| `\|` | Pipe: send one command's output into another | `printenv \| grep ROS` |
| `$VAR` | Read a variable's value | `echo $HOME` |
| `$( )` | Command substitution: run the inner command, paste its output in | `echo $(whoami)` |
| `.` / `source` | Load a file's variables into the **current** shell | `. /etc/os-release` |

### Common curl flags

| Flag | Meaning |
|---|---|
| `-o <file>` | Save the download to a file |
| `-s` | Silent (no progress bar) |
| `-S` | Still show errors when silent |
| `-L` | Follow redirects |

### Everyday commands

| Command | What it does |
|---|---|
| `pwd` | Print the folder you're in |
| `ls -la` | List all files (incl. hidden ones) with details |
| `cd ~/ros2_ws` | Go to a folder (absolute path; works from anywhere) |
| `cd ros2_ws` | Relative path; only works if `ros2_ws` is in your current folder |
| `mkdir -p a/b/c` | Make folders; `-p` creates missing parent folders too, no error if they exist |
| `rm -r folder` | Delete a folder and its contents |
| `echo "text"` | Print text |
| `export VAR=value` | Set an environment variable (this terminal only) |
| `printenv` | Print all environment variables |
| `grep word` | Keep only lines containing `word` |
| `sudo <cmd>` | Run as admin |
| `tee file` | Write input to a file **and** the screen; used with sudo: `echo "x" \| sudo tee file` |

**Key idea:** `export` is temporary (one terminal). Putting a line in `~/.bashrc` makes it run in every new terminal.

**Gotcha:** `sudo echo "x" > file` fails because the `>` runs as you, not root. Use `echo "x" | sudo tee file`.

## nano: The Terminal Text Editor

Learned mid-lesson since I skipped Phase 0 at first.

```bash
nano ~/ros2_ws/src/my_first_pkg/setup.py
```

| Keys | Action |
|---|---|
| `Ctrl+O` then `Enter` | Save |
| `Ctrl+X` | Exit |
| `Ctrl+K` | Cut current line |
| `Ctrl+W` | Search in file |

VS Code is also an option for longer Python files (and Markdown preview with `Ctrl+Shift+V`).
