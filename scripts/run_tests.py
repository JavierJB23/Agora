"""Check the BLOCK 09 RC6 files before running the complete suite in CI.
Hashes normalize line endings (Windows Git checkout). Update with future revisions.
"""
import argparse
import faulthandler
import hashlib
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {'agora/__init__.py': 'd69867c30edbc8b00f9b4ded8e054b7ebff6977e1fa0cddab6516e2d63782f7f', 'agora/answer_import.py': '1ff55e11c554a9c69a25e6cfae65e14dc86740c0bf2d3d9b3acee1ce27614ee0', 'agora/external_models.py': 'a2a08357347f21195353496927538ac247bcc5ad3eeeaef4bd4604ba7f714982', 'agora/external_ui.py': 'e5530430298fded469045aef11ffb4454c47312f6ebfe960bcaee4933c43424b', 'agora/grading.py': '08842e2e23e473e078ef7061123a5505f76ec5e50643dd27ec31dabf9b3455b4', 'agora/import_ui.py': 'b7be979c77b3a35a4905f279e6161dab82bc435e2a5c2f4d1eb06b546b2f3e1a', 'agora/legacy_lattice.py': 'f26ef276ea5d80fbdfa7a23b02c05a295abc8e95d8305fffb70eec736707c249', 'agora/legacy_recovery.py': '569e26d7a6138206d203963b64c79c17a10991b609077e8c446dc3cb8fb7c0de', 'agora/library_ui.py': 'e3259f7f802b80889fdd97919186abd077d0dfbdbfd327cc1d0890871106306c', 'agora/manual.py': '778efc72c3aa01eed2ad7e5213e21c23a97c9b03a26863b07aaa3ebbb6231296', 'agora/marked_key.py': 'ad484771693170d75385d7fdf822b33f8daa8896a58aab5936da4604e0344a0b', 'agora/mobile_session.py': '1e0aa1665bb25c2a1835ad414a3cb73e2d540589d4c6623569b7ebae35765ab7', 'agora/models.py': 'c3de519ec2a60a03228c7d497bdf6ecf3fd16a9dd8b0d58dcfd52b86f1d7f3a0', 'agora/models_ui.py': '3572d0b305b2d9dcfd8f43437fe006ba3241e1ac78fb9c39e9d24386158c2deb', 'agora/omr.py': '347e064e2a5485724e57f1d64c961c2cb238903ae8e4c506372131cfb67189c7', 'agora/pdf_pages.py': '36f8e28e770bd9ff5041909d03d7a2be139e7559c8b22a50556812af361e21d1', 'agora/progress_ui.py': '74048e72cbe82602196b09c1e22245e344f79e2660fa9f778509bfc313a9dcff', 'agora/questionnaire_recovery.py': 'fc8cad9f5a9e55fb8f2d40fa79772eaff1659bb1361f1797026cf1e8dfb0adfd', 'agora/questionnaire_ui.py': 'b6b61ec8a9c8b1c2faeba9b20e45408a3cbef7524ecd69d0c514437dc72eda7b', 'agora/questionnaires.py': '59ef1c281a84c9e1e6b7bb56a31e1e8fe9fd0421b49791434499829bb406b7a3', 'agora/storage.py': '5fcc1327eb2c130cfc628558834c3744c47fbfcbac9f361546333c844c365332', 'agora/study_plan.py': '3fd42acec694e4147138a65ac672e30593bb40899b5c6cb2fcbe8c5d04fce02b', 'agora/study_plan_ui.py': '78aac85905886f56f5b78dd889d718c72bce94208a909cd3501dc8593b4ef5d9', 'agora/template_ui.py': 'c213bb441e26ea21a84a2eed9d50cc692bc05fe9defaa33e04bab598774fc0bb', 'agora/topics.py': '08e619bc415349798b9b94533a4dc9fed1931c57d612cd591f74450d55e9a154', 'agora/topics_ui.py': 'a1ffe4d342088f685205bec1357e9bfe61d3279a5dae1675dc147fae96a19ab6', 'agora/training.py': '9861cf13bdf63b7383d5baebb785a64dcc9860ad4177b6693f1c17347c11b0c5', 'agora/training_clock.py': '6426d1b4732bf928db69a0556633ad2806eeb3e8feb5e3a6d828da2c57c64fbb', 'agora/training_ui.py': 'f3dc57e5a243db639f1fda418c5d0564ac2a394a0351085c5f32f22c708cc6e3', 'agora/transfer.py': '52992818e9ff2b5c84124e091a480824f7bdc054980dc16f383896e186f8ae02', 'agora/ui.py': '66951e04a3ac7f5bffdfe4755dbfd5cfc5e872866c07bd28d1a80d98606b5168', 'tests/test_document_limits.py': 'a676f05040c3c5be4acdcc94ab20cb1fa3cce8ee88685fd22548790fb3d41546', 'tests/test_import_documents_rc2.py': '7836c38fd41c6b6d9662b3c2767b7c961dd5e258dfaad3758b93d8d66dc4b565', 'tests/test_import_documents_rc3.py': 'ed443af53b3bb5423884dd434dafe0ecf25d7c94a75cf491900c4dfba7870fc5', 'tests/test_import_documents_rc4.py': '32b5167bd5ae221e786b938bc83cd75a077b8f5434c8cce432ae970e9368be3b', 'tests/test_legacy_rc5.py': 'd79719f4c20151afdfb10ea75767cadcd46a3914c4a028f22f27a70272a6a62a', 'tests/test_mobile_session.py': '4853ddbe3c2392adfb5680d254cade202e5aaa36664e7c7f4255c4f31370a8b7', 'tests/test_reader_rc6.py': 'eb46d3d12017aa6349610665ea79b217c2e24733f063e3883508cdaae4320d6e', 'tests/test_study_plan.py': '1062d5436ab297b40e5fcb2d37e11fe408e8bb32d54bec22327aa491c45ed558', 'tests/test_topic_progress.py': '49ee0aae6b0f8b375b9651c07127bb0530e3e9db70167ed23b9eea30e8c424d5', 'tests/test_training.py': '9336324b977d87249a3c3631f07e0c1ebaffa36bbdc51bad8c4f262d82318c30', 'tests/test_training_clock.py': '9db0791bfb118b0332f9a8fba083351aa29b5da4ef9fdc1f917c57be73e22ff9', 'tests/test_training_ui.py': 'b770edc3f4049e3cc05e1724abf0646526c88456f1b54481f2e656647dc65c75', 'tests/test_ui.py': '9810d3c488774002177f7a9b32a377fb1d619ed5b825eb9179232cf38e6b391d'}


def check_revision():
    errors = []
    for name, expected in EXPECTED.items():
        path = ROOT / name
        if not path.is_file():
            errors.append(f"Falta {name}")
        elif hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != expected:
            errors.append(f"Version distinta de BLOCK 09 RC6: {name}")
    if errors:
        print("REVISION INCOMPLETA: sube todos los archivos del BLOCK 09 RC6 respetando las carpetas.", flush=True)
        for error in errors:
            print(error, flush=True)
        return False
    print("Revision BLOCK 09 RC6 coherente.", flush=True)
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
