"""Qualify the installed wheel outside the source tree in the native container."""
import os
import subprocess
import sys


def main():
    """Install exactly the supplied wheel and execute native recognition checks."""
    target = "/tmp/analyzer"
    subprocess.run([sys.executable, "-m", "pip", "install", "--no-deps", "--target",
                    target, sys.argv[1]], check=True)
    env = dict(os.environ, PYTHONPATH=target)
    subprocess.run([sys.executable, "/workspace/tests/integration/check_recognition.py",
                    "check", "/workspace/build/recognition-cases"], env=env, check=True)


if __name__ == "__main__":
    main()
