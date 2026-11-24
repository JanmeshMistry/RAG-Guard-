"""Run the focused integration harness and emit reproducible JSON/Markdown."""

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tests.acl_evaluation import write_reports  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "acl-results")
    args = parser.parse_args()
    output = args.output.resolve()
    # Never mix old case files with a new run or silently overwrite evidence.
    if output.exists() and any(output.iterdir()):
        parser.error("output directory must be new or empty")
    (output / "cases").mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.update(
        LEYLINE_ACL_REPORT_DIR=str(output),
        LEYLINE_REQUIRE_DB="1",
        PYTHONPATH=str(ROOT / "src"),
    )
    command = [
        sys.executable,
        "-m",
        "pytest",
        "tests/test_acl_evaluation.py",
        "-vv",
        f"--junitxml={output / 'pytest.xml'}",
    ]
    with (output / "terminal.txt").open("w", encoding="utf-8") as log:
        log.write(
            "MODEL PATH: FAKE\nCOMMAND: " + subprocess.list2cmdline(command) + "\n"
        )
        log.flush()
        result = subprocess.run(  # noqa: S603
            command,
            cwd=ROOT,
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=False,
        )
    report = write_reports(output, exit_code=result.returncode)
    print((output / "terminal.txt").read_text(encoding="utf-8"))
    print(
        f"Reports: {output / 'acl-evaluation.json'} and {output / 'acl-evaluation.md'}"
    )
    print("EXTENSION FOCUSED GATE PASSED" if report["pass"] else "EXTENSION FAILED")
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
