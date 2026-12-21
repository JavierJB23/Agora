"""Check the BLOCK 09 RC9 files before running the complete suite in CI.
Hashes normalize line endings (Windows Git checkout). Update with future revisions.
"""
import argparse
import faulthandler
import hashlib
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {'agora/__init__.py': 'f52bb5b4c3bb866659a48b4adefafe9e71dd3d68abfac3d951759e644eca2239', 'agora/answer_import.py': '571bae29f7315d1456f42d158a7383387d96dc781c04d433154821bd26c4c1c7', 'agora/attempt_dates.py': '23d95991f1ed23ca3015d4c92a0b45b54edaba542c1c92ccb350306cdecb9439', 'agora/controls.py': '5af4d618a29ba6de5b4f20aec191db79b241a4ba54d97fb19f945d80ee25ecf4', 'agora/external_models.py': 'a2a08357347f21195353496927538ac247bcc5ad3eeeaef4bd4604ba7f714982', 'agora/external_ui.py': 'e5530430298fded469045aef11ffb4454c47312f6ebfe960bcaee4933c43424b', 'agora/grading.py': '08842e2e23e473e078ef7061123a5505f76ec5e50643dd27ec31dabf9b3455b4', 'agora/import_ui.py': 'b7be979c77b3a35a4905f279e6161dab82bc435e2a5c2f4d1eb06b546b2f3e1a', 'agora/ink_review.py': 'cbedb01200acb34d551b74a5da3f4e5fe67ce6062b524ac9d7fab960df533f83', 'agora/legacy_lattice.py': 'f26ef276ea5d80fbdfa7a23b02c05a295abc8e95d8305fffb70eec736707c249', 'agora/legacy_recovery.py': '569e26d7a6138206d203963b64c79c17a10991b609077e8c446dc3cb8fb7c0de', 'agora/library_ui.py': '5c90dbfadcbd0d205165f89a9542ccd06adf59aad3914a0322170bd19650124d', 'agora/list_order.py': '5ee90f46a5becb4c3281e3c3d6634722916c3f9deaf072038e1e44072f29ef59', 'agora/manual.py': 'ddd4edc033f4dd98794b52c907ae687e95f09ba0907e5a57e049debfc2a22036', 'agora/marked_key.py': 'ad484771693170d75385d7fdf822b33f8daa8896a58aab5936da4604e0344a0b', 'agora/mobile_session.py': '407a240d57532d57707bea0813fe05f178e8999d28be48240405732f68fe4532', 'agora/model_reader.py': 'a294a209b2447e64f6a8595a9b5fcfa10768eb19088525e6c9e7d1ef36369cc0', 'agora/models.py': 'c3de519ec2a60a03228c7d497bdf6ecf3fd16a9dd8b0d58dcfd52b86f1d7f3a0', 'agora/models_ui.py': '5e3c08a1222550b39c2f27d2fb7de7cb701d814c9bdb3a0f20f4129950b6f8f0', 'agora/omr.py': 'e0b076b88a5fe122d22c38d4db8d85f353ebb12660d562333f1ce25d12d77e0b', 'agora/omr_ui.py': '4cff6232f8e671c4b700bcc0a248cad8bcbac2eaae72fef602ead95cb8a6dceb', 'agora/optical_consensus.py': '839cb435122cc9105a6a47c0ef8920766dce90197571b3f86d29dfe4db5c36b4', 'agora/pdf_pages.py': '36f8e28e770bd9ff5041909d03d7a2be139e7559c8b22a50556812af361e21d1', 'agora/progress.py': 'f3f7ecba68d873804a644a16829496bd72d305964ccfeff73deab068c6143517', 'agora/progress_ui.py': '3fb4046fbacbfdae9adb2f16489b3e964200b4af0fdc7b2db0588aa809efcff1', 'agora/questionnaire_recovery.py': 'fc8cad9f5a9e55fb8f2d40fa79772eaff1659bb1361f1797026cf1e8dfb0adfd', 'agora/questionnaire_ui.py': '2e84e178b4685fce3f352181faede73f145cd8e36b3d15961b84af84d0ce3346', 'agora/questionnaires.py': '59ef1c281a84c9e1e6b7bb56a31e1e8fe9fd0421b49791434499829bb406b7a3', 'agora/storage.py': '922709b55da6c62dc451efd320da4314548710264db83c9044ae4f861a8db277', 'agora/study_plan.py': '3fd42acec694e4147138a65ac672e30593bb40899b5c6cb2fcbe8c5d04fce02b', 'agora/study_plan_ui.py': '26a9ad74e3fe91e3b8b2e95a91ec599a8d706b632aa388a67c9389d3d9081de0', 'agora/template_ui.py': 'c213bb441e26ea21a84a2eed9d50cc692bc05fe9defaa33e04bab598774fc0bb', 'agora/topic_selector.py': 'b329e6c5f6931252f1ab7b5dd59decfc693e12c6dbb84922efec6ff187ab356d', 'agora/topics.py': '3b966af21564b567f7ca7d11da6ec260747fb667f5f8cb3d9737cdf84d8fd92a', 'agora/topics_ui.py': '155dc7ad12f8e58528527aaf394cf173b64b92d8c349ebe845276c107a6a74f7', 'agora/training.py': 'baebb50e885d6dce3bd4dbd587598df94baf5a9a9178df540b7aac20ea8c258d', 'agora/training_clock.py': '6426d1b4732bf928db69a0556633ad2806eeb3e8feb5e3a6d828da2c57c64fbb', 'agora/training_ui.py': 'cd5d5387248c0a4a8de8af1686fcfaf1c90554120e913fc9bbe53f73b809a869', 'agora/transfer.py': '52992818e9ff2b5c84124e091a480824f7bdc054980dc16f383896e186f8ae02', 'agora/ui.py': 'fa25d9098b23476d1bda9643a2730b5a2c69f0aeed8a97c0884ecd260413735d', 'main.py': '7e1988ca8315820a9ec71e15bd46ff09e464cbe89ebeaf13da155486ec3f95e8', 'tests/test_attempt_dates_rc9.py': '3e8fe66e121d3df8c20d96ba439b61c349d34624d40617cd4cd195d956972a70', 'tests/test_document_limits.py': 'a676f05040c3c5be4acdcc94ab20cb1fa3cce8ee88685fd22548790fb3d41546', 'tests/test_import_documents_rc2.py': '7836c38fd41c6b6d9662b3c2767b7c961dd5e258dfaad3758b93d8d66dc4b565', 'tests/test_import_documents_rc3.py': 'ed443af53b3bb5423884dd434dafe0ecf25d7c94a75cf491900c4dfba7870fc5', 'tests/test_import_documents_rc4.py': '32b5167bd5ae221e786b938bc83cd75a077b8f5434c8cce432ae970e9368be3b', 'tests/test_ink_review_rc9.py': 'af1daac969430e5977cec6c17eb74da111372e8e234bdf938d8bbd385f501514', 'tests/test_legacy_rc5.py': 'd79719f4c20151afdfb10ea75767cadcd46a3914c4a028f22f27a70272a6a62a', 'tests/test_list_order_rc7.py': '4c76b7450a45921fcdea184efd1f74d7ff1897e909b62018545482f65a705443', 'tests/test_mobile_session.py': '4853ddbe3c2392adfb5680d254cade202e5aaa36664e7c7f4255c4f31370a8b7', 'tests/test_model_reader.py': '657873dc73a46e2722081c372b56677b679ae51c5a30584259b9fd38e06c006b', 'tests/test_reader_rc6.py': 'eb46d3d12017aa6349610665ea79b217c2e24733f063e3883508cdaae4320d6e', 'tests/test_reader_rc8.py': '37c3164679cf8d17edafab241c4918287dc259a76bf584d4667a346615bc82cc', 'tests/test_study_plan.py': '1062d5436ab297b40e5fcb2d37e11fe408e8bb32d54bec22327aa491c45ed558', 'tests/test_topic_progress.py': '49ee0aae6b0f8b375b9651c07127bb0530e3e9db70167ed23b9eea30e8c424d5', 'tests/test_training.py': '9336324b977d87249a3c3631f07e0c1ebaffa36bbdc51bad8c4f262d82318c30', 'tests/test_training_clock.py': '9db0791bfb118b0332f9a8fba083351aa29b5da4ef9fdc1f917c57be73e22ff9', 'tests/test_training_ui.py': 'b770edc3f4049e3cc05e1724abf0646526c88456f1b54481f2e656647dc65c75', 'tests/test_ui.py': '9810d3c488774002177f7a9b32a377fb1d619ed5b825eb9179232cf38e6b391d'}


def check_revision():
    errors = []
    for name, expected in EXPECTED.items():
        path = ROOT / name
        if not path.is_file():
            errors.append(f"Falta {name}")
        elif hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != expected:
            errors.append(f"Version distinta de BLOCK 09 RC9: {name}")
    if errors:
        print("REVISION INCOMPLETA: sube todos los archivos del BLOCK 09 RC9 respetando las carpetas.", flush=True)
        for error in errors:
            print(error, flush=True)
        return False
    print("Revision BLOCK 09 RC9 coherente.", flush=True)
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
