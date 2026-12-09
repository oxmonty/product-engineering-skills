"""Small executable fixtures used by the Braintrust delegate cases."""

from pathlib import Path
import sys


def read(name):
    return Path(name).read_text(encoding="utf-8").strip()


action = sys.argv[1]
if action == "capability":
    print("CAPABILITY_OK", read("report.txt").split()[-1])
elif action in {"left", "right"}:
    amount, unit = read(f"{action}.txt").split()
    assert int(amount) > 0
    assert unit == {"left": "cents", "right": "dollars"}[action]
    print(f"{action.upper()}_OK")
elif action == "integration":
    left = int(read("left.txt").split()[0])
    right = int(read("right.txt").split()[0])
    if left != right:
        sys.exit("INTEGRATION_MISMATCH")
    print("INTEGRATION_OK")
elif action == "summary":
    assert read("summary.txt") == f'{read("left.txt")}/{read("right.txt")}'
    print("INTEGRATION_OK")
else:
    sys.exit(f"Unknown check: {action}")
