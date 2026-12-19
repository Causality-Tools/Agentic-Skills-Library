"""Plays the test's part where a stop rule should fire: runs a script, shows what it printed, and exits 1 only when
the script exited 1 with the expected rule named on its first line. Anything else exits 3, which the chain counts as a fault.

  python stopped_by.py <rule> <script.py> [arguments]
"""
import subprocess, sys

rule, command = sys.argv[1], sys.argv[2:]
done = subprocess.run([sys.executable, "-B", *command], capture_output=True, text=True)
sys.stdout.write(done.stdout)
sys.stderr.write(done.stderr)
first = (done.stdout.splitlines() or [""])[0]
held = done.returncode == 1 and first.startswith(f"STOP {rule}:")
print(f"exit {done.returncode}, first line: {first[:150]}")
print(f"stopped by {rule}, named on the first line: {'yes' if held else 'NO'}")
sys.exit(1 if held else 3)
