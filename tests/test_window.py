"""The window without a screen: every page in every language, and one real data check.
ACADEMIC_AUDIT_ENGINE must name an engine's Python. SHOTS=folder keeps pictures."""
import os
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["ACADEMIC_AUDIT_HOME"] = tempfile.mkdtemp(prefix="aa-test-")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import academic_audit as a
from PyQt5 import QtGui, QtWidgets

errors = []
sys.excepthook = lambda *e: (errors.append(e), sys.__excepthook__(*e))
app = QtWidgets.QApplication([])
for f in (a.HERE / "packaging/fonts").glob("*.ttf"):
    QtGui.QFontDatabase.addApplicationFont(str(f))
a.engine.assistant_state = lambda who, run: "ready"
a.engine.online = lambda: True
shots = os.environ.get("SHOTS")


def settle(until=lambda: False, limit=0.25):
    t = time.time()
    while time.time() - t < limit and not until():
        app.processEvents()
        time.sleep(.01)


def shot(win, name):
    settle()
    page = win.centralWidget()
    for w in page.findChildren(QtWidgets.QPushButton):
        if w.isVisible():
            assert w.height() >= w.sizeHint().height() - 1, (a.lang(), name, w.text(), "squeezed")
            assert w.width() >= w.sizeHint().width() - 1, (a.lang(), name, w.text(), "cut")
    if shots:
        win.grab().save(f"{shots}/{a.lang()}-{name}.png")


sample = a.HERE / "tests/sample.csv"
paper = Path(os.environ["ACADEMIC_AUDIT_HOME"]) / "Smith 2020.pdf"
supp = paper.with_name("Smith 2020 supplement.pdf")
odd = paper.with_name("notes.xyz")
for p in (paper, supp, odd):
    p.write_bytes(b"%PDF-1.4 " + p.name.encode())
a.settings["assistant"] = "claude"
win = a.Window()
win.show()
for code in (os.environ.get("LANGS_ONLY") or ",".join(a.LANGS)).split(","):
    a.keep(lang=code)
    for n, name in enumerate(a.Wizard.PAGES):
        win.show_page(a.Wizard(win, n))
        shot(win, f"{n + 1}-{name}")
    win.go_home()
    shot(win, "7-home")
    drop, line = win.centralWidget().findChild(a.Drop), win.centralWidget().doi
    assert line.width() > 400 and drop.geometry().bottom() < line.geometry().top(), (drop.geometry(), line.geometry())
    home = win.centralWidget()
    home.doi.setText("nothing here")
    home.find()
    assert home.warn.isVisible() and home.warn.text() == a._("doi_unclear")
    a.fetch.fetch = lambda text, to, run, tell: a.fetch.Paper(
        doi="10.1/x", title="A title that is long enough to be put on two lines, as most are in medicine and biology", journal="J", year="2020",
        retracted=True, page="https://doi.org/10.1/x", listed=False, files=[
            {"name": "x.pdf", "kind": "article", "state": "refused", "path": "", "from": "", "note": ""},
            {"name": "s1.csv", "kind": "supplement", "state": "found", "path": str(sample), "from": "PubMed Central", "note": ""},
            {"name": "s2.xlsx", "kind": "supplement", "state": "missing", "path": "", "from": "", "note": "preprint"}])
    home.doi.setText("10.1000/x")
    home.find()
    settle(lambda: isinstance(win.centralWidget(), a.Fetched), 5)
    shot(win, "7b-fetched")
    assert win.centralWidget().missing == ["x.pdf", "s2.xlsx"]
    win.centralWidget().take([str(paper)])                # the person brings the paper: it is no longer missing
    page = win.centralWidget()
    assert page.missing == ["s2.xlsx"] and [f["role"] for f in page.files] == ["data", "article"], page.files
    shot(win, "7c-completed")
    page.forward()
    assert isinstance(win.centralWidget(), a.Files) and win.centralWidget().files[0]["fetched"]["missing"] == ["s2.xlsx"]
    win.take_files([str(p) for p in (paper, supp, sample, odd)])
    roles = {f["name"]: f["role"] for f in win.centralWidget().files}
    assert roles == {paper.name: "article", supp.name: "supplement", "sample.csv": "data", odd.name: "unread"}, roles
    page = win.centralWidget()
    settle(lambda: page.paper.isVisible(), 30)
    assert page.go.isEnabled() and not page.sure.isVisible()
    shot(win, "8-files")
    for f in page.files:                                # the wrong file as the paper: it must be confirmed
        if f["name"] in (paper.name, supp.name):
            f["role"] = "article" if f["name"] == supp.name else "supplement"
    page.look()
    settle(lambda: page.sure.isVisible(), 30)
    assert page.sure.isVisible() and not page.go.isEnabled()
    shot(win, "8b-doubt")
    page.sure.setChecked(True)
    assert page.go.isEnabled()
    win.show_page(a.Settings(win))
    shot(win, "9-settings")
    box = win.centralWidget().findChild(a.AssistantBox)
    box.group.button(0).setChecked(True)                # Claude: the recommended model is said, first and chosen
    box.offer()
    assert box.lines.isVisible() and box.lines.count() == 3 and box.lines.currentIndex() == 0 and a._("recommended") in box.lines.itemText(0)
    assert a._("recommended") not in box.lines.itemText(1) and a.engine.claude_model() == a.engine.CLAUDE_MODELS[0]
    a.keep(claude_model=a.engine.CLAUDE_MODELS[1])
    box.offer()
    assert box.lines.currentIndex() == 1 and a.assistant_name("claude").endswith(a.engine.CLAUDE_MODELS[1].capitalize())
    a.keep(claude_model="gone")                          # a line that no longer exists falls back on the recommended one
    assert a.engine.claude_model() == a.engine.CLAUDE_MODELS[0]
    a.keep(claude_model=None)
    shot(win, "9a-models")
    box.group.button(2).setChecked(True)
    box.buttons("")
    box.local_answer({"models": ["/m/qwen-big.gguf", "other"], "model": "/m/qwen-big.gguf", "context": 131072,
                      "sees": False}, None)
    shot(win, "9b-local")
    a.keep(assistant="claude")
    win.start(a.engine.sort_files([sample]), None)
    settle(lambda: isinstance(win.centralWidget(), a.Report), 60)
    page = win.centralWidget()
    assert isinstance(page, a.Report), page
    kinds = [i["kind"] for i in page.report["items"]]
    assert kinds[0] == "copied_block", kinds
    states = {c["check"]: c["state"] for c in page.report["coverage"]}
    assert states["raw_data"] == "done" and states["panels"] == "nothing_to_check" and "failed" not in states.values(), states
    page.list.setCurrentRow(2)
    shot(win, "10-report")
    text = page.view.toPlainText()                      # the evidence itself, and how the check works
    assert "Mouse 2" in text and a.W["how_copied_block"][a.ORDER.index(code)][:60] in text and a._("the_rows") in text
    first = page.report["items"][0]
    first["words"] = {"title": "T", "plain": "p", "detail": "long reasoning 4711", "own_figures": ["4711"]}
    page.report["grounds"] = [{"claim": "c", "because": "b", "items": [first["id"]]}]
    win.show_report(page.case, page.report)
    page = win.centralWidget()
    assert a._("grounds") in page.view.toPlainText()
    page.jump(a.QtCore.QUrl("item:" + first["id"]))
    assert "long reasoning 4711" in page.view.toPlainText()
    first.pop("words")
    page.report.pop("grounds")
    demo = {**page.report, "biases": {"clinical": True, "designs": ["C"], "question": "?", "items": [
        {"id": b["id"], "verdict": v, "weight": w, "direction": d, "authors": t, "why": "why", "quote": "quote",
         "authors_quote": "", "next": "next", "unproven": True, "passages": []}
        for b, v, w, d, t in zip(a.BIASES, ("risk", "risk", "risk", "handled", "unclear"),
                                 ("major", "moderate", "minor", "minor", "minor"), ("over", "under", "harms", "either", "either"),
                                 ("absent", "partly", "discussed", "unsure", "absent"))]}}
    win.show_report(page.case, demo)
    page = win.centralWidget()
    rows = [page.list.item(n) for n in range(page.list.count())]
    assert sum(isinstance(r.data(a.QtCore.Qt.UserRole), str) and r.data(a.QtCore.Qt.UserRole).startswith("bias:") for r in rows) == 3
    for n, r in enumerate(rows):
        if r.flags() & a.QtCore.Qt.ItemIsEnabled:
            page.list.setCurrentRow(n)
            assert len(page.view.toPlainText()) > 40
    assert a.bias_name(demo["biases"]["items"][2]) in page.view.toPlainText()
    a.save_pdf(page.report, page.name, str(page.case / "r.pdf"), page.case)
    assert (page.case / "r.pdf").read_bytes()[:4] == b"%PDF"
    for kind, n in {"flat_with_hard_stop": {"n": 13488, "min": 8.0, "max": 49997.0, "ceiling": 50000.0, "ks_p": .8},
                    "rounding_vanishes": {"round_hundreds_first": .1455, "round_hundreds_second": .0113},
                    "mixed_fonts": {"fonts": {"Cambria": 6744, "Calibri": 6744}},
                    "repeated_identifier": {"repeated": [13, 49], "n": 101},
                    "rows_out_of_order": {"identifiers": [64, 51], "n": 101, "blocks": 3}}.items():
        text = a.one({"kind": kind, "source": "data", "files": ["f"],
                      "cases": [{"numbers": n, "sheet": "", "columns": ["x"], "rows": []}]})
        assert "{" not in text.replace("body{", ""), text
win.close()
assert not errors
print("ok")
