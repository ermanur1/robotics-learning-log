# Python Fundamentals

## Python Fundamentals

Done as a standalone foundation before returning to ROS 2.

| Step | Topic |
|---|---|
| 1 | Variables and data types |
| 2 | Operators and conditionals |
| 3 | Loops |
| 4 | Functions |
| 5 | Lists and dictionaries |
| 6 | Classes and objects |
| 7 | Imports and modules |

### Classes and objects (hardest part)
- **Class** = blank government ID form (blueprint).
- **Object** = one filled-out copy.
- **`self`** = "this particular form being filled out right now."
- `__init__` runs automatically when an object is created and fills in its starting data.

### `if __name__ == "__main__":`
"Launched vs. borrowed":
- File run directly → `__name__` is `"__main__"`, so the block runs.
- File imported by another file → `__name__` is the file's name, so the block is skipped.

### Exercise: `Light` class
Built a `Light` class with state (on/off) and methods to change it.

Bugs found:
| Bug | Fix |
|---|---|
| `__init__` had a parameter that was never used | Use it (assign to `self.something`) or remove it |
| Changed state without `self.` (e.g. `is_on = True`) | Must be `self.is_on = True`, otherwise it's just a local variable |
| Wrong method call syntax | Call on the object with parentheses: `my_light.turn_on()` |
| Indentation errors | Caused by typing in a plain text box, not a concept gap; use nano/VS Code |
