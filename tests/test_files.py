"""Which file is the paper? Publishers' real naming habits; a wrong answer here once left a paper unread."""
import os
import sys
import tempfile
import zipfile
from pathlib import Path

os.environ["ACADEMIC_AUDIT_HOME"] = tempfile.mkdtemp(prefix="aa-test-")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import engine as e

PAPERS = ("s12940-026-01362-z_reference", "s41586-020-2012-7", "1-s2.0-S0140673620311806-main", "journal.pone.0123456",
          "nejmoa2034577", "bmj.n1234.full", "Simon2019", "basis of design", "10.1101_2020.03.22.20040758v3", "ciaa1234",
          "jama_smith_2020_oi_200001", "Essai version finale", "PIIS0140673620311806")
SUPPLEMENTS = ("12940_2026_1362_MOESM1_ESM", "41586_2020_2012_MOESM3_ESM", "1-s2.0-S0140673620311806-mmc1", "journal.pone.0123456.s001",
               "nejmoa2034577_appendix", "nejmoa2034577_protocol", "Table S1", "Figure_S3", "smith_2020_SI", "smith SI", "supp2",
               "supplementary data", "annexe 2", "S1 File", "ESM", "peer_review_file", "reporting summary")
for n in PAPERS:
    assert not e.SUPPLEMENT.search(n), n
for n in SUPPLEMENTS:
    assert e.SUPPLEMENT.search(n), n


def word(path, text):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", f"<w:document><w:t>{text}</w:t></w:document>")


d = Path(tempfile.mkdtemp())
word(d / "12940_2026_1362_MOESM2_ESM.docx", "Supplementary Material. Table S1 " + "x " * 9000)
(d / "s12940-026-01362-z_reference.pdf").write_bytes(b"%PDF-1.4")
assert {f["name"][:3]: f["role"] for f in e.sort_files([d])} == {"129": "supplement", "s12": "article"}
d = Path(tempfile.mkdtemp())                          # names that say nothing: the contents decide
word(d / "document1.docx", "Additional file 1. Supplementary table of doses " + "x " * 9000)
word(d / "document2.docx", "Title. Abstract Background. Keywords: a, b. Introduction")
assert {f["name"]: f["role"] for f in e.sort_files([d])} == {"document1.docx": "supplement", "document2.docx": "article"}
# figures the assistant worked out itself are told apart from those it was given, rounding and spaces aside
item = {"cases": [{"numbers": {"n": 13488, "max": 49997.0, "share": .1455}}], "words": {"detail": "1962"}}
assert e.own_figures("13 488 valeurs, 49\u202f997, 14,55 %, 14,6 %, 15 %, 0.15, et 1962 cas", item) == ["1962"]
print("ok")
