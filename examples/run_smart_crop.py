import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.smart_crop_service import run_from_environment


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: python examples/run_smart_crop.py IMAGE_PATH SOURCE_NAME")
    variants = run_from_environment(sys.argv[1], sys.argv[2])
    print(json.dumps([variant.__dict__ for variant in variants], indent=2))
