"""Check the FIX04 training files before running the complete suite in CI.
Hashes normalize line endings (Windows Git checkout). Update with future revisions.
"""
import argparse
import faulthandler
import hashlib
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {'agora/__init__.py': 'aad66bfec1016e144ccc56281c26f167e76b6b2de4f0e78d9e7ec6ff502e01bb', 'agora/training.py': 'dc932cddb442f0eef9cd263cf80a98d3642e2bfe500c3aec3ef801953ae28113', 'agora/training_ui.py': 'd2a0f6e4eb61f82cac614f94c3d6bd0f0c6949514be0cd7c710293f1ecbd68c4', 'agora/ui.py': 'c3f1a39f8f7f302afa15723b28a7fe78e3b1d8c71d324be34c979188142cbcfd', 'tests/test_training.py': '9336324b977d87249a3c3631f07e0c1ebaffa36bbdc51bad8c4f262d82318c30', 'tests/test_training_ui.py': '77e492880f85b32dfe0e7c3f0b9b0ce284f29bfd50bd128019c47663dccfdcdf', 'agora/progress_ui.py': 'fe186bf355bd759ef7c480dd6e2e11ce01c0f524036d031a31891a74e3eb1262', 'tests/test_topic_progress.py': '49ee0aae6b0f8b375b9651c07127bb0530e3e9db70167ed23b9eea30e8c424d5'}


def check_revision():
    errors = []
    for name, expected in EXPECTED.items():
        path = ROOT / name
        if not path.is_file():
            errors.append(f"Falta {name}")
        elif hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != expected:
            errors.append(f"Version distinta de FIX04: {name}")
    if errors:
        print("REVISION INCOMPLETA: sube todos los archivos del FIX04 respetando las carpetas.", flush=True)
        for error in errors:
            print(error, flush=True)
        return False
    print("Revision FIX04 coherente.", flush=True)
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
