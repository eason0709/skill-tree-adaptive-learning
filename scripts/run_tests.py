from __future__ import annotations

import subprocess
import sys

commands = [
    [sys.executable, "-m", "compileall", "."],
    [sys.executable, "-m", "pytest"],
]

for command in commands:
    print("Running:", " ".join(command))
    result = subprocess.run(command)
    if result.returncode != 0:
        raise SystemExit(result.returncode)
