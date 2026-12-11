"""Check the BLOCK 09 RC3 files before running the complete suite in CI.
Hashes normalize line endings (Windows Git checkout). Update with future revisions.
"""
import argparse
import faulthandler
import hashlib
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {'agora/__init__.py': '503bade12aa18b1b59c4ebc4c2a3d913345424b32d37863a5c175e2b68d5ae63', 'agora/answer_import.py': '18e43254f53916ff7f3e27125b397d7fc371b641db1727ade700dddd5c1e9cf6', 'agora/external_models.py': 'a2a08357347f21195353496927538ac247bcc5ad3eeeaef4bd4604ba7f714982', 'agora/external_ui.py': 'e5530430298fded469045aef11ffb4454c47312f6ebfe960bcaee4933c43424b', 'agora/grading.py': '08842e2e23e473e078ef7061123a5505f76ec5e50643dd27ec31dabf9b3455b4', 'agora/import_ui.py': 'b7be979c77b3a35a4905f279e6161dab82bc435e2a5c2f4d1eb06b546b2f3e1a', 'agora/library_ui.py': 'e3259f7f802b80889fdd97919186abd077d0dfbdbfd327cc1d0890871106306c', 'agora/manual.py': '2366d9abbd14a76e2f29e5d7ba16d511af5ae2debb307fa832ffc8f98c667276', 'agora/mobile_session.py': '1e0aa1665bb25c2a1835ad414a3cb73e2d540589d4c6623569b7ebae35765ab7', 'agora/models.py': 'c3de519ec2a60a03228c7d497bdf6ecf3fd16a9dd8b0d58dcfd52b86f1d7f3a0', 'agora/models_ui.py': '3572d0b305b2d9dcfd8f43437fe006ba3241e1ac78fb9c39e9d24386158c2deb', 'agora/pdf_pages.py': '36f8e28e770bd9ff5041909d03d7a2be139e7559c8b22a50556812af361e21d1', 'agora/progress_ui.py': '74048e72cbe82602196b09c1e22245e344f79e2660fa9f778509bfc313a9dcff', 'agora/questionnaire_recovery.py': '771f09e94feb0adff2d5f23cb3df8ad937c31530144872740fd707bbd7228ade', 'agora/questionnaire_ui.py': 'b6b61ec8a9c8b1c2faeba9b20e45408a3cbef7524ecd69d0c514437dc72eda7b', 'agora/questionnaires.py': '8df45985b0f70b84f2931b47855a318eb7d5e3e5b034711d33aeab60b3c29f13', 'agora/storage.py': '5fcc1327eb2c130cfc628558834c3744c47fbfcbac9f361546333c844c365332', 'agora/study_plan.py': '3fd42acec694e4147138a65ac672e30593bb40899b5c6cb2fcbe8c5d04fce02b', 'agora/study_plan_ui.py': '78aac85905886f56f5b78dd889d718c72bce94208a909cd3501dc8593b4ef5d9', 'agora/template_ui.py': '59466ff77daeafb4c86c77cc40aecf3e17c2a06d42b2b0236feabb846fcf9335', 'agora/topics.py': '08e619bc415349798b9b94533a4dc9fed1931c57d612cd591f74450d55e9a154', 'agora/topics_ui.py': 'a1ffe4d342088f685205bec1357e9bfe61d3279a5dae1675dc147fae96a19ab6', 'agora/training.py': 'dc932cddb442f0eef9cd263cf80a98d3642e2bfe500c3aec3ef801953ae28113', 'agora/training_ui.py': '7f01b956c1c80f74d646eb04fb80632ed6a44b585f396b526e33c01d223a3e37', 'agora/transfer.py': '52992818e9ff2b5c84124e091a480824f7bdc054980dc16f383896e186f8ae02', 'agora/ui.py': 'a3193aad30480f9377ede8ecb34aa2d890941833fffb27c361661e89fe87a74e', 'tests/test_document_limits.py': 'a676f05040c3c5be4acdcc94ab20cb1fa3cce8ee88685fd22548790fb3d41546', 'tests/test_import_documents_rc2.py': '7836c38fd41c6b6d9662b3c2767b7c961dd5e258dfaad3758b93d8d66dc4b565', 'tests/test_import_documents_rc3.py': 'ed443af53b3bb5423884dd434dafe0ecf25d7c94a75cf491900c4dfba7870fc5', 'tests/test_mobile_session.py': '4853ddbe3c2392adfb5680d254cade202e5aaa36664e7c7f4255c4f31370a8b7', 'tests/test_study_plan.py': '1062d5436ab297b40e5fcb2d37e11fe408e8bb32d54bec22327aa491c45ed558', 'tests/test_topic_progress.py': '49ee0aae6b0f8b375b9651c07127bb0530e3e9db70167ed23b9eea30e8c424d5', 'tests/test_training.py': '9336324b977d87249a3c3631f07e0c1ebaffa36bbdc51bad8c4f262d82318c30', 'tests/test_training_ui.py': '77e492880f85b32dfe0e7c3f0b9b0ce284f29bfd50bd128019c47663dccfdcdf'}


def check_revision():
    errors = []
    for name, expected in EXPECTED.items():
        path = ROOT / name
        if not path.is_file():
            errors.append(f"Falta {name}")
        elif hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != expected:
            errors.append(f"Version distinta de BLOCK 09 RC3: {name}")
    if errors:
        print("REVISION INCOMPLETA: sube todos los archivos del BLOCK 09 RC3 respetando las carpetas.", flush=True)
        for error in errors:
            print(error, flush=True)
        return False
    print("Revision BLOCK 09 RC3 coherente.", flush=True)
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
