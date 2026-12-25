"""Install and exercise an unpacked repository's wheel outside its source directory."""

import argparse
import json
import os
import subprocess
import sys
import sysconfig
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
NAME = "evalreceiptdiff"
CASES = [["examples/safe.json"], ["examples/broken.json"]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--install",
        action="store_true",
        help="Install the single wheel in dist/ into the current environment",
    )
    parser.add_argument(
        "--no-deps",
        action="store_true",
        help="For an environment with dependencies already installed",
    )
    args = parser.parse_args()
    if args.install:
        wheels = list((ROOT / "dist").glob("*.whl"))
        if len(wheels) != 1:
            raise SystemExit("Build exactly one wheel in dist/ first.")
        flags = ["--no-deps"] if args.no_deps else []
        subprocess.run([sys.executable, "-m", "pip", "install", *flags, str(wheels[0])], check=True)
    if version(NAME) != "0.2.1":
        raise SystemExit("The installed distribution is not v0.2.1.")
    exe = Path(sysconfig.get_path("scripts")) / (NAME + (".exe" if os.name == "nt" else ""))
    if not exe.is_file():
        raise SystemExit(f"Missing installed console script: {exe}")
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", OMP_NUM_THREADS="1")
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)
    with TemporaryDirectory(prefix="release-cli-") as temp:
        for i, case in enumerate(CASES):
            arg = [str(ROOT / x) if x.startswith("examples/") else x for x in case]
            result = subprocess.run(
                [str(exe), *arg],
                cwd=temp,
                env=env,
                text=True,
                encoding="utf-8",
                capture_output=True,
            )
            expected = i % 2
            if result.returncode != expected or json.loads(result.stdout)["pass"] != (
                expected == 0
            ):
                raise SystemExit(
                    f"{NAME}: expected code {expected}, got {result.returncode}: {result.stderr}"
                )
            print(f"{NAME}: {' '.join(case)} -> {expected}")


if __name__ == "__main__":
    main()
