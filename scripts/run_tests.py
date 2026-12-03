"""Check the FIX03A training files before running the complete suite in CI.
Hashes normalize line endings (Windows Git checkout). Update with future revisions.
"""
import argparse
import faulthandler
import hashlib
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {'agora/__init__.py': '9b35648e393eb1cc93236ad97b2c34cfeed5851355526f5b2ce7eac8d9c043bf', 'agora/training.py': 'e626e8454c707835325da73247090e4d0ef9209553d12c15a5be85aaa70934f7', 'agora/training_ui.py': 'e7bb1341f21156f472edb4dd442d5f309163367c4f008fac1944eee68ea70e64', 'agora/ui.py': 'c3f1a39f8f7f302afa15723b28a7fe78e3b1d8c71d324be34c979188142cbcfd', 'tests/test_training.py': '3884fa176a7795ccb7255a1e3a9b85e3c48e446d92c8ba535f72d27dece1505d', 'tests/test_training_ui.py': 'dbe57e618d1a28a3b284c91a0e9d9853d3ab9176d9ac2cf78308aa992cdef686'}


def check_revision():
    errors = []
    for name, expected in EXPECTED.items():
        path = ROOT / name
        if not path.is_file():
            errors.append(f"Falta {name}")
        elif hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != expected:
            errors.append(f"Version distinta de FIX03A: {name}")
    if errors:
        print("REVISION INCOMPLETA: sube todos los archivos del FIX03A respetando las carpetas.", flush=True)
        for error in errors:
            print(error, flush=True)
        return False
    print("Revision FIX03A coherente.", flush=True)
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    if not check_revision():
        return 1
    if args.check_only:
        return 0
    sys.path.insert(0, str(ROOT))
    # Capture Python stacks if the suite stalls, e.g. inside a modal Qt dialog.
    faulthandler.enable()
    faulthandler.dump_traceback_later(360, repeat=True)
    try:
        suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        return 0 if result.wasSuccessful() else 1
    finally:
        faulthandler.cancel_dump_traceback_later()


if __name__ == "__main__":
    raise SystemExit(main())
