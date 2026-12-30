#!/usr/bin/env python3
"""Academic Audit — the window. Drop a paper and its files, read what does not add up."""
import html
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from PyQt5 import QtCore, QtGui, QtPrintSupport, QtWidgets

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine
import fetch
from biases import BIASES, SOURCES
from words import LANGS, ORDER, W, described

VERSION = "0.1.9"
Qt = QtCore.Qt
HERE = Path(__file__).resolve().parent
SITES = {"claude": "https://claude.com/product/claude-code", "agy": "https://antigravity.google/",
         "local": "https://lmstudio.ai/"}
NAMES = {"claude": "Claude", "agy": "Gemini", "local": "local"}
FIRMS = {"claude": "Anthropic", "agy": "Google"}
LICENCE = f"https://github.com/{engine.TOOLKIT}/blob/main/LICENSE"
# The Reader's palettes: bg, fg, accent, text on accent, card, pressed
THEMES = {
    "SAUGE": ("#d9e0d4", "#1e2a21", "#4c7a5b", "#ffffff", "#f7f9f4", "#b5c2b2"),
    "LIGHT": ("#ffffff", "#000000", "#000000", "#ffffff", "#ffffff", "#e6e6e6"),
    "DARK": ("#000000", "#ffffff", "#ffffff", "#000000", "#000000", "#333333"),
    "LAVANDE": ("#1f1a2e", "#f4efff", "#b8a4ff", "#1f1a2e", "#3b3352", "#5a4f78"),
    "NORDIQUE": ("#2e3440", "#eceff4", "#88c0d0", "#2e3440", "#3b4252", "#4c566a"),
    "TERRACOTTA": ("#e6d9cc", "#2b211b", "#c25e38", "#ffffff", "#fcf7f1", "#c8b6a5"),
}
settings = engine.load_settings()


def lang():
    code = settings.get("lang") or QtCore.QLocale.system().name()[:2].lower()
    return code if code in LANGS else "en"


def _(key, *args):
    text = W[key][ORDER.index(lang())] if key in W else key
    return text.format(*args) if args else text


def keep(**more):
    settings.update(more)
    engine.save_settings(settings)


class Work(QtCore.QThread):
    """One job away from the window; `job(self)` may call say(kind, text)."""
    said = QtCore.pyqtSignal(str, str)
    ended = QtCore.pyqtSignal(object, object)      # result, exception

    def __init__(self, parent, job):
        super().__init__(parent)
        self.job, self.runner = job, engine.Runner()

    def run(self):
        try:
            self.ended.emit(self.job(self), None)
        except Exception as e:                       # shown to the person, details kept for support
            self.ended.emit(None, e)

    def stop(self):
        self.runner.stop()


def label(text="", name=None, wrap=True):
    w = QtWidgets.QLabel(text)
    w.setWordWrap(wrap)
    w.setTextFormat(Qt.PlainText)
    if name:
        w.setObjectName(name)
    return w


def button(text, act, main=False):
    b = QtWidgets.QPushButton(text)
    b.setCursor(Qt.PointingHandCursor)
    b.clicked.connect(lambda *a: act())
    if main:
        b.setObjectName("main")
        b.setDefault(True)
    return b


def row(*widgets, stretch_first=False):
    h = QtWidgets.QHBoxLayout()
    if stretch_first:
        h.addStretch(1)
    for w in widgets:
        h.addStretch(1) if w is None else h.addWidget(w)
    return h


class Page(QtWidgets.QWidget):
    """A column of comfortable width in the middle of the window."""

    def __init__(self, win, title=None, width=760):
        super().__init__()
        self.win = win
        outer = QtWidgets.QHBoxLayout(self)
        outer.setContentsMargins(28, 22, 28, 22)
        box = QtWidgets.QWidget()
        box.setMaximumWidth(width)
        outer.addStretch(1)
        outer.addWidget(box, 1000)
        outer.addStretch(1)
        self.col = QtWidgets.QVBoxLayout(box)
        self.col.setContentsMargins(0, 0, 0, 0)
        self.col.setSpacing(14)
        if title:
            self.col.addWidget(label(title, "title"))


def scrolled(space=14):
    """(area, column): a column that scrolls when the window is too small for it, never squeezes."""
    area, inner = QtWidgets.QScrollArea(), QtWidgets.QWidget()
    area.setWidgetResizable(True)
    area.setFrameShape(QtWidgets.QFrame.NoFrame)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    area.setFocusPolicy(Qt.NoFocus)
    col = QtWidgets.QVBoxLayout(inner)
    col.setContentsMargins(0, 0, 12, 0)
    col.setSpacing(space)
    area.setWidget(inner)
    return area, col


class Drop(QtWidgets.QFrame):
    dropped = QtCore.pyqtSignal(list)

    def __init__(self):
        super().__init__()
        self.setObjectName("drop")
        self.setAcceptDrops(True)
        self.setMinimumHeight(175)
        v = QtWidgets.QVBoxLayout(self)
        v.addStretch(1)
        for text, name in ((_("drop"), "big"), (_("drop_more"), "dim")):
            w = label(text, name)
            w.setAlignment(Qt.AlignCenter)
            v.addWidget(w)
        v.addSpacing(10)
        v.addLayout(row(None, button(_("choose_files"), self.choose, True), None))
        v.addStretch(1)

    def choose(self):
        names, _f = QtWidgets.QFileDialog.getOpenFileNames(self, _("choose_files"), settings.get("last_dir", ""))
        if names:
            keep(last_dir=str(Path(names[0]).parent))
            self.dropped.emit(names)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        names = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if names:
            self.dropped.emit(names)


class Home(Page):
    def __init__(self, win, pasted="", trouble=""):
        super().__init__(win)
        head = QtWidgets.QVBoxLayout()
        head.setSpacing(2)
        head.addWidget(label("Academic Audit", "title"))
        head.addWidget(label(_("tagline"), "dim"))
        top = QtWidgets.QHBoxLayout()
        top.addLayout(head, 1)
        top.addWidget(button(_("settings"), lambda: win.show_page(Settings(win))), 0, Qt.AlignTop)
        self.col.addLayout(top)
        drop = Drop()
        drop.dropped.connect(win.take_files)
        self.col.addWidget(drop)
        self.col.addWidget(label(_("by_doi"), "head"))
        self.doi = QtWidgets.QLineEdit(pasted)
        self.doi.setPlaceholderText("10.1371/journal.pone.0278282")
        self.doi.setAccessibleName(_("by_doi"))
        self.doi.returnPressed.connect(self.find)
        self.doi.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        line = QtWidgets.QHBoxLayout()
        line.addWidget(self.doi, 1)
        line.addWidget(button(_("find_paper"), self.find))
        self.col.addLayout(line)
        self.warn = label(trouble, "warn")
        self.warn.setVisible(bool(trouble))
        self.col.addWidget(self.warn)
        self.col.addWidget(label(_("by_doi_help"), "dim"))
        self.col.addWidget(label(_("recent"), "head"))
        self.list = QtWidgets.QListWidget()
        self.list.setAccessibleName(_("recent"))
        for case, name, when in earlier():
            it = QtWidgets.QListWidgetItem(f"{name}\n{when}")
            it.setData(Qt.UserRole, str(case))
            self.list.addItem(it)
        self.list.itemActivated.connect(self.open)
        self.list.itemClicked.connect(self.open)
        if self.list.count():
            self.list.setMinimumHeight(70)
            self.col.addWidget(self.list, 1)
        else:
            self.col.addWidget(label(_("none_yet"), "dim"))
            self.col.addStretch(1)

    def find(self):
        text = self.doi.text().strip()
        if not fetch.understand(text):
            self.warn.setText(_("doi_unclear"))
            return self.warn.show()
        self.win.show_page(Fetch(self.win, text))

    def open(self, it):
        case = Path(it.data(Qt.UserRole))
        self.win.show_report(case, json.loads((case / "report.json").read_text("utf-8")))


def earlier():
    out = []
    try:
        for p in sorted(engine.cases_dir().glob("*/report.json"), reverse=True)[:50]:
            r = json.loads(p.read_text("utf-8"))
            name = next((f["name"] for f in r["files"] if f["role"] == "article"), r["files"][0]["name"])
            out.append((p.parent, name, r["date"]))
    except (OSError, ValueError, KeyError, IndexError):
        pass
    return out


def assistant_name(who):
    """"Claude Opus", "Gemini (gemini-4-neon-high)": the model that will do the work, by name."""
    if who == "claude":
        return f"Claude {engine.claude_model().capitalize()}"
    return NAMES.get(who, "") + (f" ({settings['agy_model']})" if who == "agy" and settings.get("agy_model") else "")


class Files(Page):
    def __init__(self, win, files):
        super().__init__(win, _("your_files"))
        self.files = files
        self.col.addWidget(label(_("files_help"), "dim"))
        area, inner = QtWidgets.QScrollArea(), QtWidgets.QWidget()
        area.setWidgetResizable(True)
        area.setFrameShape(QtWidgets.QFrame.NoFrame)
        v = QtWidgets.QVBoxLayout(inner)
        v.setContentsMargins(0, 0, 0, 0)
        for f in files:
            card = QtWidgets.QFrame()
            card.setObjectName("card")
            h = QtWidgets.QHBoxLayout(card)
            name = label(f["name"])
            name.setToolTip(f["path"])
            h.addWidget(name, 1)
            size = f["size"]
            h.addWidget(label(f"{size / 1e6:.1f} MB" if size > 1e5 else f"{max(1, size // 1000)} KB", "dim", False))
            if f["role"] == "unread":
                h.addWidget(label(_("unread"), "dim", False))
            else:
                roles = [f["role"]] if f["role"] in ("data", "figure") else ["article", "supplement"]
                pick = QtWidgets.QComboBox()
                pick.setAccessibleName(f["name"])
                for r in roles:
                    pick.addItem(_(r), r)
                pick.setCurrentIndex(roles.index(f["role"]))
                pick.setEnabled(len(roles) > 1)
                pick.currentIndexChanged.connect(lambda i, f=f, p=pick: self.role(f, p.itemData(i)))
                h.addWidget(pick)
            v.addWidget(card)
        v.addStretch(1)
        area.setWidget(inner)
        self.col.addWidget(area, 1)
        self.paper = label("", "head")
        self.doubt = label("", "warn")
        self.sure = QtWidgets.QCheckBox(_("it_is_right"))
        for x in (self.paper, self.doubt, self.sure):
            x.hide()
            self.col.addWidget(x)
        self.sure.toggled.connect(lambda on: self.go.setEnabled(on))
        self.col.addWidget(label(_("which_check"), "head"))
        who = settings.get("assistant")
        self.full = self.radio(_("full_local") if who == "local" else _("full", assistant_name(who), FIRMS.get(who, ""))) if who else None
        self.quick = self.radio(_("quick"))
        (self.full if self.full and any(f["role"] == "article" for f in files) else self.quick).setChecked(True)
        self.warn = label("", "warn")
        self.warn.hide()
        self.col.addWidget(self.warn)
        self.go = button(_("start"), self.start, True)
        self.col.addLayout(row(button(_("back"), win.go_home), None, self.go))
        self.look()

    def radio(self, text):
        """A radio button whose sentence wraps."""
        r = QtWidgets.QRadioButton()
        r.setAccessibleName(text)
        t = label(text)
        t.mousePressEvent = lambda e: r.setChecked(True)
        h = QtWidgets.QHBoxLayout()
        h.addWidget(r, 0, Qt.AlignTop)
        h.addWidget(t, 1)
        self.col.addLayout(h)
        return r

    def role(self, f, role):
        f["role"] = role
        self.look()

    def look(self):
        """Says which paper will be read, by its title; a doubtful one must be confirmed."""
        self.asked = getattr(self, "asked", 0) + 1
        mine, files = self.asked, [dict(f) for f in self.files]
        self.go.setEnabled(False)
        w = self.win.work(lambda w: engine.which_paper(files, w.runner))

        def end(found, error):
            if mine != self.asked:                     # a role changed meanwhile
                return
            found = found or {"title": "", "doubt": ""}
            none, doubt = found["doubt"] == "none", found["doubt"] in ("supplement", "several")
            self.paper.setText(_("paper_none") if none else f"{_('paper_is')}\n{found['title'] or _('paper_no_title')}")
            self.paper.show()
            self.doubt.setText(_("doubt_" + found["doubt"]) if doubt else "")
            self.doubt.setVisible(doubt)
            self.sure.blockSignals(True)
            self.sure.setChecked(False)
            self.sure.blockSignals(False)
            self.sure.setVisible(doubt)
            self.go.setEnabled(not doubt)
        w.ended.connect(end)
        w.start()

    def start(self):
        full = bool(self.full and self.full.isChecked())
        if not full and not any(f["role"] in ("data", "figure") or f["name"].lower().endswith(".pdf") for f in self.files):
            self.warn.setText(_("no_data"))
            self.warn.show()
            return
        self.win.start(self.files, settings.get("assistant") if full else None)


class Steps(QtWidgets.QWidget):
    """The steps of a long job, the current one marked."""

    def __init__(self, keys):
        super().__init__()
        v = QtWidgets.QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        self.rows, self.now = {}, None
        for k in keys:
            w = label("○  " + _(k), "step")
            self.rows[k] = w
            v.addWidget(w)

    def at(self, key):
        for k, w in self.rows.items():
            if k == key:
                break
            w.setText("✓  " + _(k))
        if key in self.rows:
            self.rows[key].setText("●  " + _(key))
        self.now = key

    def all_done(self):
        for k, w in self.rows.items():
            w.setText("✓  " + _(k))


class Fetch(Page):
    """Looks for the paper and its supplements, step by step."""

    def __init__(self, win, text):
        super().__init__(win, _("fetching"))
        self.text = text
        self.col.addWidget(label(text, "dim"))
        self.steps = Steps(["get_who", "get_archive", "get_publisher", "get_copies", "get_deposits"])
        self.col.addWidget(self.steps)
        bar = QtWidgets.QProgressBar()
        bar.setRange(0, 0)
        bar.setTextVisible(False)
        self.col.addWidget(bar)
        self.col.addStretch(1)
        self.col.addLayout(row(None, button(_("stop"), self.stop)))
        to = engine.home() / "fetched" / str(int(time.time() * 1000))
        self.work = win.work(lambda w: fetch.fetch(text, to, w.runner, lambda k: w.said.emit("step", k)))
        self.work.said.connect(lambda kind, key: self.steps.at(key))
        self.work.ended.connect(self.end)
        self.work.start()

    def stop(self):
        self.work.stop()

    def end(self, paper, error):
        if paper is not None:
            self.win.show_page(Fetched(self.win, paper))
        elif isinstance(error, engine.Stopped):
            self.win.show_page(Home(self.win, self.text))
        elif getattr(error, "key", "") in W:
            self.win.show_page(Home(self.win, self.text, _(error.key)))
        else:
            self.win.show_page(Trouble(self.win, error, self.work.runner))


class Fetched(Page):
    """What was obtained and what was not; nothing starts before the person has seen it."""

    def __init__(self, win, paper, more=()):
        super().__init__(win, _("got"))
        self.paper, self.more = paper, list(more)
        self.col.addWidget(label(paper["title"], "head"))
        self.col.addWidget(label(" · ".join(x for x in (paper["journal"], paper["year"], paper["doi"]) if x), "dim"))
        if paper["retracted"]:
            self.col.addWidget(label(_("retracted"), "warn"))
        area, inner = QtWidgets.QScrollArea(), QtWidgets.QWidget()
        area.setWidgetResizable(True)
        area.setFrameShape(QtWidgets.QFrame.NoFrame)
        v = QtWidgets.QVBoxLayout(inner)
        v.setContentsMargins(0, 0, 0, 0)
        self.missing = fetch.still_missing(paper, self.more)
        for f in paper["files"]:
            given = f["state"] != "found" and f["name"] not in self.missing
            v.addWidget(self.line(f["name"], _("added") if given else _("got_" + f["state"]), f["state"] == "found" or given,
                                  " · ".join(x for x in (_(f["kind"]), f["from"], _("note_" + f["note"]) if f["note"] else "") if x)))
        for f in self.more:
            v.addWidget(self.line(f["name"], _("added"), True, ""))
        v.addStretch(1)
        area.setWidget(inner)
        self.col.addWidget(area, 1)
        if not paper["listed"]:
            self.col.addWidget(label(_("got_unlisted"), "warn"))
        if self.missing:
            self.col.addWidget(label(_("got_gap"), "warn"))
        self.setAcceptDrops(True)
        self.col.addLayout(row(button(_("open_page"), lambda: QtGui.QDesktopServices.openUrl(QtCore.QUrl(paper["page"]))),
                               button(_("add_files"), self.choose), None))
        self.files = fetch.files_of(paper, self.more)
        self.go = button(_("go_on"), self.forward, True)
        self.go.setEnabled(bool(self.files))
        self.col.addLayout(row(button(_("back"), lambda: win.show_page(Home(win, paper["doi"]))), None, self.go))

    def line(self, name, state, good, more):
        card = QtWidgets.QFrame()
        card.setObjectName("card")
        h = QtWidgets.QHBoxLayout(card)
        box = QtWidgets.QVBoxLayout()
        box.setSpacing(0)
        box.addWidget(label(name))
        if more:
            box.addWidget(label(more, "dim"))
        h.addLayout(box, 1)
        h.addWidget(label(("✓  " if good else "✗  ") + state, "dim" if good else "warn", False))
        return card

    def choose(self):
        names, _f = QtWidgets.QFileDialog.getOpenFileNames(self, _("choose_files"), settings.get("last_dir", ""))
        if names:
            keep(last_dir=str(Path(names[0]).parent))
            self.take(names)

    def take(self, names):
        known = {f["path"] for f in self.more}
        self.win.show_page(Fetched(self.win, self.paper, self.more + [f for f in engine.sort_files(names) if f["path"] not in known]))

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        names = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if names:
            self.take(names)

    def forward(self):
        p = self.paper
        self.files[0]["fetched"] = {**{k: p[k] for k in ("doi", "title", "journal", "year", "retracted", "listed")}, "missing": self.missing}
        self.win.show_page(Files(self.win, self.files))


class Progress(Page):
    def __init__(self, win, files, who):
        super().__init__(win, _("working"))
        self.col.addWidget(label(_("working_help"), "dim"))
        self.steps = Steps(["doing_data", "doing_tools"] + (["doing_review", "doing_biases", "doing_double_check", "doing_words"] if who else []))
        self.col.addWidget(self.steps)
        bar = QtWidgets.QProgressBar()
        bar.setRange(0, 0)
        bar.setTextVisible(False)
        self.col.addWidget(bar)
        self.time = label("", "dim")
        self.col.addWidget(self.time)
        self.col.addStretch(1)
        self.col.addLayout(row(None, button(_("stop"), self.stop)))
        self.files = files
        self.t0 = time.monotonic()
        clock = QtCore.QTimer(self)
        clock.timeout.connect(self.tick)
        clock.start(1000)
        self.case = None

        def job(w):
            self.case = engine.make_case(files)
            return engine.review(self.case, files, who, LANGS[lang()], w.runner,
                                 lambda k: w.said.emit("step", k), lambda t: None)
        self.work = win.work(job)
        self.work.said.connect(lambda kind, text: self.steps.at(text))
        self.work.ended.connect(self.end)
        self.work.start()

    def tick(self):
        s = int(time.monotonic() - self.t0)
        self.time.setText(_("elapsed", s // 60, s % 60))

    def stop(self):
        self.work.stop()

    def end(self, report, error):
        if report:
            self.win.show_report(self.case, report)
        elif isinstance(error, engine.Stopped):
            self.win.go_home()
        else:
            self.win.show_page(Trouble(self.win, error, self.work.runner, self.files))


def details(error, runner):
    more = getattr(error, "details", "") or f"{type(error).__name__}: {error}"
    text = f"Academic Audit {VERSION} · {sys.platform}\n{more}\n\n" + "\n".join(runner.log[-4:] if runner else [])
    return text.replace(str(Path.home()), "~")


class Trouble(Page):
    def __init__(self, win, error, runner, files=None):
        super().__init__(win, _("went_wrong"))
        key = getattr(error, "key", "")
        if key in W:
            self.col.addWidget(label(_(key)))
        if key == "article_unreadable" and files:
            self.col.addLayout(row(button(_("change_files"), lambda: win.show_page(Files(win, files)), True), None))
        self.col.addLayout(row(button(_("copy_details"), lambda: QtWidgets.QApplication.clipboard().setText(
            details(error, runner))), None, button(_("home"), win.go_home, True)))
        self.col.addStretch(1)


def title_of(i):
    known = i["kind"] if i["kind"] in W else "tool_signal"
    return (i.get("words") or {}).get("title") or (i.get("title", "") if i["source"] == "paper" else _(known))


class Report(Page):
    def __init__(self, win, case, report):
        super().__init__(win, width=1200)
        self.case, self.report = case, report
        name = next((f["name"] for f in report["files"] if f["role"] == "article"), report["files"][0]["name"])
        self.name = name
        self.col.addLayout(row(button(_("home"), win.go_home), label(name, "head"), None,
                               button(_("open_folder"), self.folder), button(_("save_pdf"), self.pdf, True)))
        self.col.itemAt(self.col.count() - 1).layout().setStretch(1, 10)
        self.col.addWidget(label(_("anomaly_note"), "dim"))
        split = QtWidgets.QSplitter()
        self.list = QtWidgets.QListWidget()
        self.list.setWordWrap(True)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.setMinimumWidth(260)
        self.list.setAccessibleName(_("report"))
        self.view = QtWidgets.QTextBrowser()
        self.view.setOpenLinks(False)
        self.view.setSearchPaths([str(case)])
        self.view.anchorClicked.connect(self.jump)
        split.addWidget(self.list)
        split.addWidget(self.view)
        split.setSizes([360, 700])
        split.setChildrenCollapsible(False)
        self.col.addWidget(split, 1)
        self.add(_("overview"), "overview")
        for level in (1, 2, 3, 4):
            items = [i for i in report["items"] if i["level"] == level]
            if items:
                h = QtWidgets.QListWidgetItem(f"{_('level%d' % level)} ({len(items)})")
                h.setFlags(Qt.NoItemFlags)
                f = h.font()
                f.setBold(True)
                h.setFont(f)
                self.list.addItem(h)
                for i in items:
                    self.add(title_of(i), i)
        b = report.get("biases") or {}
        if b.get("clinical") and b.get("designs"):
            risks = [i for i in b["items"] if i["verdict"] == "risk"]
            h = QtWidgets.QListWidgetItem(f"{_('biases')} ({len(risks)})")
            h.setFlags(Qt.NoItemFlags)
            f = h.font()
            f.setBold(True)
            h.setFont(f)
            self.list.addItem(h)
            self.add(_("overview") + " · " + _("biases"), "biases")
            for i in risks:
                self.add(bias_name(i), f"bias:{b['items'].index(i)}")
        self.list.currentItemChanged.connect(self.show_item)
        self.list.setCurrentRow(0)

    def add(self, text, what):
        it = QtWidgets.QListWidgetItem(text)
        it.setData(Qt.UserRole, what if isinstance(what, str) else self.report["items"].index(what))
        self.list.addItem(it)

    def jump(self, url):
        """A link "item:i3" of the overview opens that point."""
        for n in range(self.list.count()):
            what = self.list.item(n).data(Qt.UserRole)
            if isinstance(what, int) and url.toString() == "item:" + str(self.report["items"][what].get("id")):
                self.list.setCurrentRow(n)

    def show_item(self, it, _old=None):
        what = it.data(Qt.UserRole) if it else None
        if what is not None:
            self.view.setHtml(sheet() + (
                overview(self.report) if what == "overview" else biases_overview(self.report["biases"]) if what == "biases"
                else one_bias(self.report["biases"]["items"][int(what[5:])]) if isinstance(what, str)
                else one(self.report["items"][what])))

    def folder(self):
        QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(str(self.case)))

    def pdf(self):
        to, _f = QtWidgets.QFileDialog.getSaveFileName(self, _("save_pdf"), str(self.case / (Path(self.name).stem
                                                       + " - Academic Audit.pdf")), "PDF (*.pdf)")
        if to:
            save_pdf(self.report, self.name, to, self.case)


def save_pdf(report, name, to, case):
    p = QtPrintSupport.QPrinter(QtPrintSupport.QPrinter.HighResolution)
    p.setOutputFormat(QtPrintSupport.QPrinter.PdfFormat)
    p.setPageSize(QtPrintSupport.QPrinter.A4)
    p.setPageMargins(18, 18, 18, 18, QtPrintSupport.QPrinter.Millimeter)
    p.setOutputFileName(to)
    parts = [sheet("#000000"), f"<h1>{esc(name)}</h1><p class=dim>Academic Audit {VERSION} · {esc(report['date'])}"
             + (f" · {(report.get('model') or {}).get('name') or NAMES[report['assistant']]}" if report.get("assistant") else "")
             + "</p>",
             f"<p class=dim>{esc(_('anomaly_note'))}</p>", overview(report)]
    for level in (1, 2, 3):
        items = [i for i in report["items"] if i["level"] == level]
        if items:
            parts.append(f"<h1>{esc(_('level%d' % level))}</h1>" + "".join(map(one, items)))
    b = report.get("biases") or {}
    if b.get("clinical") and b.get("designs"):
        parts.append(biases_overview(b) + "".join(one_bias(i) for i in b["items"] if i["verdict"] == "risk"))
    if report.get("assistant"):
        parts.append("<p class=dim>Forensic Metascience AI Toolkit, The Metascience Observatory (2026), modified · "
                     f"https://github.com/{engine.TOOLKIT}</p>")
    d = QtGui.QTextDocument()
    d.setDefaultFont(QtGui.QFont("Roboto", 10))
    d.setMetaInformation(QtGui.QTextDocument.DocumentUrl, QtCore.QUrl.fromLocalFile(str(case) + "/").toString())
    d.setHtml("".join(parts))
    d.print_(p)


def esc(x):
    return html.escape(str(x)).replace("\n", "<br>")


def sheet(fg=None):
    fg = fg or THEMES[theme()][1]
    link = THEMES[theme()][2] if fg != "#000000" or theme() != "DARK" else "#1a5fb4"
    return (f"<style>body{{color:{fg}}} a{{color:{link}}} h1{{font-size:x-large;font-weight:500}} h2{{font-size:large;"
            "font-weight:500;margin-top:18px} p,li,td{line-height:140%} td{padding:3px 14px 3px 0}</style>")


def one(i):
    w = i.get("words") or {}
    out = [f"<h1>{esc(title_of(i))}</h1>"]

    def part(key, text):
        if text:
            out.append(f"<h2>{esc(_(key))}</h2><p>{esc(text)}</p>")
    own = "see_" + i["kind"] in W and i["source"] != "paper"
    part("seen", w.get("plain") or i.get("text", "") or (observed(i) if own else ""))
    out += spread(i)
    part("detail", w.get("detail", ""))
    if w.get("own_figures"):
        out.append(f"<p><small>{esc(_('own_figures', ', '.join(w['own_figures'])))}</small></p>")
    if i.get("picture"):
        size = QtGui.QImageReader(i["picture"]).size()
        out.append(f'<p><img src="{esc(i["picture"])}" width="{WIDE if size.width() < 0 else min(WIDE, size.width())}"></p>')
    c = i.get("check")
    part("second_look", f"{_(c['verdict'])} {c['reason']}" if c else _("not_checked_twice") if i["source"] == "tool" else "")
    part("innocent", w.get("innocent") or (_("inn_" + i["kind"]) if own else ""))
    part("to_settle", w.get("next", ""))
    part("how", _("how_" + i["kind"]) if "how_" + i["kind"] in W and i["source"] != "paper" else "")
    out.append(f"<h2>{esc(_('evidence'))}</h2>")
    if i["source"] == "paper":
        if i.get("where"):
            out.append(f"<p>{esc(i['where'])}</p>")
        part("quote", f"“{i['quote']}”" if i.get("quote") else "")
        for key, what in (("printed", i.get("reported")), ("recalculated", i.get("computed"))):
            if what:
                out.append(f"<p><b>{esc(_(key))}</b> · " + esc(", ".join(f"{k}: {v}" for k, v in what.items())
                                                              if isinstance(what, dict) else what) + "</p>")
        if w and i.get("text"):
            part("original_words", i["text"] + (f"\n{i['notes']}" if i.get("notes") else ""))
        if i.get("also"):
            out.append(f"<h2>{esc(_('also'))}</h2>" + "".join(
                f"<p><b>{esc(title_of(x))}</b><br>{esc(x.get('text') or observed(x))}"
                + (f"<br><small>{esc(x['where'])}</small>" if x.get("where") else "") + "</p>" for x in i["also"]))
        return "".join(out)
    if w and own:
        out.append(f"<p>{esc(observed(i))}</p>")
    cells = [("file", ", ".join(i["files"]))]
    if i["source"] == "tool":
        cells.append(("tool", f"{_('c_' + i['tool'])} · {i['kind']}"))
    for c in i.get("cases", []):
        cells.append(("columns", (f"{c['sheet']} · " if c["sheet"] else "")
                      + " · ".join(x for x in c["columns"] if x != "minus")))
        if c["rows"]:
            cells.append(("rows", ", ".join(map(str, c["rows"]))))
    out.append("<table>" + "".join(f"<tr><td>{esc(_(k))}</td><td>{esc(v)}</td></tr>" for k, v in cells) + "</table>")
    for c in i.get("cases", []):
        x = c.get("extract")
        if x and x["rows"]:
            marked = [k for k, h in enumerate(x["header"]) if h in c["columns"]]
            out.append(f"<h2>{esc(_('the_rows'))}</h2><table border=1 cellspacing=0 cellpadding=3><tr><td></td>" + "".join(
                f"<td><b>{esc(h)}</b></td>" for h in x["header"]) + "</tr>" + "".join(
                f"<tr><td><small>{esc(r[0])}</small></td>" + "".join(
                    f"<td>{'<b>' if k in marked else ''}{esc(v)}{'</b>' if k in marked else ''}</td>" for k, v in enumerate(r[1:]))
                + "</tr>" for r in x["rows"]) + "</table>")
    if i["source"] == "tool" and not own:
        out.append(f"<p><small>{esc(json.dumps(i['evidence'], ensure_ascii=False)[:1200])}</small></p>")
    return "".join(out)


WIDE = 560


def spread(i):
    """A small bar chart of each flat distribution: what "too even" looks like."""
    out = []
    for n, c in enumerate(i.get("cases", [])):
        tenths = c["numbers"].get("tenths")
        if not tenths or not max(tenths):
            continue
        fg, accent = QtGui.QColor("#1e2a21"), QtGui.QColor("#4c7a5b")
        im = QtGui.QImage(1120, 330, QtGui.QImage.Format_RGB32)
        im.fill(Qt.white)
        p = QtGui.QPainter(im)
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        f = QtGui.QFont("Roboto")
        f.setPixelSize(24)
        p.setFont(f)
        ceiling = c["numbers"]["ceiling"]
        for k, v in enumerate(tenths):
            h, x = int(210 * v / max(tenths)), 20 + k * 109
            p.fillRect(x, 250 - h, 96, h, accent)
            p.setPen(fg)
            p.drawText(QtCore.QRect(x, 250 - h - 34, 96, 30), Qt.AlignCenter, str(v))
            p.drawText(QtCore.QRect(x - 6, 256, 108, 30), Qt.AlignCenter, f"{ceiling * k / 10:g}–{ceiling * (k + 1) / 10:g}"
                       if ceiling < 1000 else f"{ceiling * k / 10000:g}–{ceiling * (k + 1) / 10000:g}k")
        p.end()
        folder = engine.home() / "drawn"
        folder.mkdir(parents=True, exist_ok=True)
        to = folder / f"spread-{abs(hash((tuple(tenths), ceiling)))}.png"
        im.save(str(to))
        out.append(f"<p><small>{esc(_('the_spread'))} · {esc(' · '.join(x for x in c['columns'] if x != 'minus'))}</small><br>"
                   f'<img src="{QtCore.QUrl.fromLocalFile(str(to)).toString()}" width="{WIDE}" height="{WIDE * 330 // 1120}"></p>')
        if len(out) == 2:                              # two are enough to see it; the others say the same
            break
    return out


def observed(i):
    return described(i, lang())


def bias_name(i):
    return next(b["names"][ORDER.index(lang())] for b in BIASES if b["id"] == i["id"])


def one_bias(i):
    out = [f"<h1>{esc(bias_name(i))}</h1><p><b>{esc(_('b_' + i['weight']))}</b></p>"]

    def part(key, text, quote=""):
        out.append(f"<h2>{esc(_(key))}</h2><p>{esc(text)}</p>" + (f"<p><i>“{esc(quote)}”</i></p>" if quote else ""))
    part("seen", i["why"], i["quote"])
    if i.get("unproven"):
        out.append(f"<p><b>{esc(_('b_unproven'))}</b></p>")
    if i.get("detail"):
        part("detail", i["detail"])
    part("b_direction", _("b_" + i["direction"]))
    part("b_authors", _("b_" + i["authors"]), i["authors_quote"])
    if i["next"]:
        part("to_settle", i["next"])
    return "".join(out)


def biases_overview(b):
    out = [f"<h1>{esc(_('biases'))}</h1><p>{esc(_('b_note'))}</p>"]
    if b["question"]:
        out.append(f"<h2>{esc(_('b_question'))}</h2><p>{esc(b['question'])}</p>")
    risks = [i for i in b["items"] if i["verdict"] == "risk"]
    if not risks:
        out.append(f"<p>{esc(_('b_none'))}</p>")
    for weight in ("major", "moderate", "minor"):
        some = [i for i in risks if i["weight"] == weight]
        if some:
            out.append(f"<h2>{esc(_('b_' + weight))}</h2><ul>" + "".join(
                f"<li><b>{esc(bias_name(i))}</b><br>{esc(_('b_' + i['direction']))} {esc(_('b_' + i['authors']))}</li>"
                for i in some) + "</ul>")
    for verdict in ("unclear", "handled"):
        some = [i for i in b["items"] if i["verdict"] == verdict]
        if some:
            out.append(f"<h2>{esc(_('b_' + verdict))}</h2><ul>" + "".join(
                f"<li><b>{esc(bias_name(i))}</b><br>{esc(i['why'])}</li>" for i in some) + "</ul>")
    out.append(f"<h2>{esc(_('b_sources'))}</h2><p><small>" + "<br>".join(map(esc, SOURCES)) + "</small></p>")
    return "".join(out)


def overview(r):
    out = [f"<h1>{esc(_('overview'))}</h1>"]
    state = {c["check"]: c["state"] for c in r.get("coverage", [])}
    if state.get("paper_review") == "failed":
        out.append(f"<p style='background:#c0392b;color:#ffffff'><b>&nbsp;{esc(_('not_reviewed'))}&nbsp;</b></p>")
    got = r.get("source") or {}
    if got.get("retracted"):
        out.append(f"<p style='background:#c0392b;color:#ffffff'><b>&nbsp;{esc(_('retracted'))}&nbsp;</b></p>")
    if got.get("missing"):
        out.append(f"<p><b>{esc(_('not_got'))}</b> {esc(', '.join(got['missing']))}</p>")
    if r.get("summary"):
        out.append(f"<p>{esc(r['summary'])}</p>")
    if r.get("grounds"):
        titles = {i.get("id"): title_of(i) for i in r["items"]}
        out.append(f"<h2>{esc(_('grounds'))}</h2>" + "".join(
            f"<p><b>{esc(g['claim'])}</b><br>{esc(g['because'])}" + (f"<br><small>{esc(_('see_points'))} " + " · ".join(
                f'<a href="item:{esc(x)}">{esc(titles[x])}</a>' for x in g["items"] if x in titles) + "</small>" if g["items"] else "")
            + "</p>" for g in r["grounds"]))
    if r.get("assistant") and (r.get("model") or {}).get("name"):
        out.append(f"<p><small>{esc(_('model'))} : {esc(r['model']['name'])}</small></p>")
    if not any(i["level"] < 4 for i in r["items"]) and state.get("paper_review") != "failed":
        out.append(f"<p>{esc(_('nothing_found'))}</p>")
    out.append("<p>" + "<br>".join(f"{esc(_('level%d' % n))}: {c}" for n in (1, 2, 3, 4)
                                   if (c := sum(i["level"] == n for i in r["items"]))) + "</p>")
    if r["unchecked"]:
        out.append(f"<h2>{esc(_('unchecked'))}</h2><ul>" + "".join(f"<li>{esc(_(u))}</li>" for u in r["unchecked"])
                   + "</ul>")
    if r.get("coverage"):
        out.append(f"<h2>{esc(_('coverage'))}</h2><table>" + "".join(
            f"<tr><td>{esc(_('c_' + c['check']))}</td><td>{esc(_('s_' + c['state']))}</td></tr>" for c in r["coverage"])
            + "</table>")
    out.append(f"<h2>{esc(_('files_state'))}</h2><table>" + "".join(
        f"<tr><td>{esc(f['name'])}</td><td>{esc(_(f['state']))}</td></tr>" for f in r["files"]) + "</table>")
    return "".join(out)


class AssistantBox(QtWidgets.QWidget):
    """Choose an assistant; it is asked a real question before it counts as ready."""
    changed = QtCore.pyqtSignal()

    def __init__(self, win):
        super().__init__()
        self.win, self.state = win, "ready"
        v = QtWidgets.QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        self.group = QtWidgets.QButtonGroup(self)
        for n, (who, key) in enumerate((("claude", "claude_sub"), ("agy", "agy_sub"), ("local", "local_sub"),
                                         (None, "no_sub"))):
            b = QtWidgets.QRadioButton(_(key))
            b.setChecked("assistant" in settings and settings["assistant"] == who)
            self.group.addButton(b, n)
            v.addWidget(b)
        self.mine = QtWidgets.QWidget()                 # my own model: where, and which
        form = QtWidgets.QVBoxLayout(self.mine)
        form.setContentsMargins(26, 0, 0, 0)
        form.addWidget(label(_("local_where"), "dim"))
        self.where = QtWidgets.QLineEdit(settings.get("local_url", ""))
        self.where.setPlaceholderText("192.168.1.20:8093")
        self.where.setAccessibleName(_("local_where"))
        self.where.returnPressed.connect(self.check)
        go = button(_("again"), self.check)
        form.addLayout(row(self.where, go))
        self.models = QtWidgets.QComboBox()
        self.models.setAccessibleName(_("local_which"))
        self.models.activated.connect(lambda i: (keep(local_model=self.models.itemData(i)), self.check()))
        self.models.hide()
        form.addWidget(self.models)
        self.lines = QtWidgets.QComboBox()              # Claude's or Gemini's model
        self.lines.setAccessibleName(_("model"))
        self.lines.activated.connect(self.pick_model)
        self.lines.setSizeAdjustPolicy(QtWidgets.QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.lines.setMinimumContentsLength(20)
        self.lines.hide()
        v.insertWidget(3, self.mine)                     # under its own choice
        self.places = v
        self.note = label("", "dim")
        v.addWidget(self.note)
        self.get = button(_("get_it"), lambda: QtGui.QDesktopServices.openUrl(QtCore.QUrl(SITES[self.who()])))
        self.sign = button(_("sign_in"), self.sign_in)
        self.again = button(_("again"), self.check)
        v.addLayout(row(self.get, self.sign, self.again, None))
        self.group.buttonClicked.connect(lambda b: self.check())
        self.buttons("")
        if self.group.checkedId() < 0:
            self.state = "none"
        self.offer()

    def offer(self, gemini=()):
        """The models of the chosen assistant, the recommended one first and chosen unless the person decides otherwise."""
        who = self.who() if self.group.checkedId() >= 0 else None
        self.lines.clear()
        if who == "claude":
            for m in engine.CLAUDE_MODELS:
                first = f" ({_('recommended')})" if m == engine.CLAUDE_MODELS[0] else ""
                self.lines.addItem(f"Claude {m.capitalize()}{first} · {_('m_' + m)}", m)
            self.lines.setCurrentIndex(engine.CLAUDE_MODELS.index(engine.claude_model()))
        elif who == "agy" and gemini:
            for m in gemini:
                self.lines.addItem(m + (f" ({_('recommended')})" if m == gemini[0] else ""), m)
            self.lines.setCurrentIndex(gemini.index(settings["agy_model"]) if settings.get("agy_model") in gemini else 0)
        elif who == "agy":
            w = self.win.work(lambda w: engine.gemini_models(w.runner))
            w.ended.connect(lambda names, error: self.offer(names) if names and self.who() == "agy" else None)
            w.start()
        self.places.removeWidget(self.lines)            # under its own assistant
        self.places.insertWidget(2 if who == "agy" else 1, self.lines)
        self.lines.setVisible(self.lines.count() > 0)

    def pick_model(self, n):
        keep(**{"claude_model" if self.who() == "claude" else "agy_model": self.lines.itemData(n)})
        self.check()

    def who(self):
        return ("claude", "agy", "local", None)[self.group.checkedId()]

    def buttons(self, state):
        self.mine.setVisible(self.who() == "local" and self.group.checkedId() >= 0)
        self.get.setVisible(state in ("missing", "local_missing") and not (self.who() == "local" and self.where.text().strip()))
        self.sign.setVisible(state == "signed_out")
        self.again.setVisible(state in ("missing", "signed_out"))

    def check(self):
        who = self.who()
        self.state = "ready" if who is None else "checking"
        if (who == "claude") != (self.lines.itemData(0) in engine.CLAUDE_MODELS) or who not in ("claude", "agy"):
            self.offer()
        self.buttons("")
        self.note.setText("" if who is None else _("checking_local" if who == "local" else "checking"))
        self.changed.emit()
        if who is None:
            keep(assistant=None)
            return
        if who == "local":
            keep(local_url=self.where.text().strip())
            w = self.win.work(lambda w: engine.local_state(w.runner))
            w.ended.connect(self.local_answer)
            w.start()
            return
        w = self.win.work(lambda w: engine.assistant_state(who, w.runner))
        w.ended.connect(lambda state, error: self.answer(who, state or "signed_out"))
        w.start()

    def local_answer(self, server, error):
        if self.who() != "local":
            return
        self.answer("local", "ready" if server else "local_missing")
        if not server:
            key = getattr(error, "key", "")
            self.note.setText(_(key if key in ("bad_address", "not_private", "local_memory") else
                                "no_answer_there" if self.where.text().strip() else "local_missing"))
            return
        self.models.clear()
        for m in server["models"]:
            self.models.addItem(os.path.basename(m), m)
        self.models.setCurrentIndex(server["models"].index(server["model"]))
        self.models.setVisible(True)
        size = QtCore.QLocale(lang()).toString(server["context"])
        self.note.setText("\n".join([_("ready"), _("local_" + engine.local_depth(server), size)]
                                    + ([] if server["sees"] else [_("local_blind")])))

    def answer(self, who, state):
        if who != self.who():
            return
        self.state = state
        self.note.setText(_(state) + (f" · {engine.USED[who]}" if state == "ready" and engine.USED.get(who) else ""))
        if who == "claude" and state == "signed_out" and engine.claude_model() != engine.CLAUDE_MODELS[0]:
            self.note.setText(_("model_refused"))
        self.buttons(state)
        if state == "ready":
            keep(assistant=who)
        self.changed.emit()

    def sign_in(self):
        who = self.who()
        self.note.setText(_("sign_in_help"))
        self.buttons("")
        argv = [engine.which("claude"), "auth", "login"] if who == "claude" else [engine.which("agy"), "login"]
        w = self.win.work(lambda w: w.runner.run(argv, timeout=300))
        w.ended.connect(lambda *a: self.check() if who == self.who() else None)
        w.start()


class EngineBox(QtWidgets.QWidget):
    changed = QtCore.pyqtSignal()

    def __init__(self, win):
        super().__init__()
        self.win, self.error, self.worker = win, None, None
        self.done = bool(engine.engine_python()) and not engine.outdated()
        v = QtWidgets.QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        self.steps = Steps(engine.INSTALL_STEPS)
        v.addWidget(self.steps)
        self.bar = QtWidgets.QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setRange(0, 0)
        v.addWidget(self.bar)
        self.note = label("", "dim")
        v.addWidget(self.note)
        self.go = button(_("install"), self.start, True)
        self.halt = button(_("stop"), lambda: self.worker.stop())
        self.copy = button(_("copy_details"), lambda: QtWidgets.QApplication.clipboard().setText(
            details(self.error, self.worker.runner)))
        v.addLayout(row(self.go, self.halt, self.copy, None))
        self.look()

    def look(self, running=False):
        self.bar.setVisible(running)
        self.halt.setVisible(running)
        self.go.setVisible(not running and not self.done)
        self.copy.setVisible(bool(self.error))
        if self.done:
            self.steps.all_done()
            self.note.setText(_("installed"))

    def start(self):
        self.error = None
        self.note.setText("")
        self.worker = w = self.win.work(lambda w: engine.install(
            w.runner, lambda k: w.said.emit("step", k), lambda t: w.said.emit("line", t)))
        w.said.connect(lambda kind, t: self.steps.at(t) if kind == "step" else self.note.setText(t[:110]))
        w.ended.connect(self.end)
        w.start()
        self.look(True)

    def end(self, result, error):
        self.done = error is None
        self.error = None if isinstance(error, engine.Stopped) else error
        self.go.setText(_("retry"))
        self.note.setText(_(getattr(error, "key", "install_failed")) if self.error else "")
        self.look()
        self.changed.emit()


class Wizard(Page):
    """The first start: one question per screen."""
    PAGES = ("hello", "computer", "assistant", "privacy", "engine", "done")

    def __init__(self, win, at=0):
        super().__init__(win, width=640)
        self.at = at
        name = self.PAGES[at]
        self.col.addWidget(label(f"{at + 1} / {len(self.PAGES)}", "dim"))
        self.col.addWidget(label(_("w_" + name), "title"))
        self.more = button(_("next"), self.forward, True)
        area, self.body = scrolled()
        self.col.addWidget(area, 1)
        getattr(self, name)()
        self.body.addStretch(1)
        self.foot = row(button(_("back"), self.backward), None) if at else row(None)
        self.foot.addWidget(self.more)
        self.col.addLayout(self.foot)

    def turn(self, at):
        self.win.show_page(Wizard(self.win, at))

    def forward(self):
        if self.at == len(self.PAGES) - 1:
            self.finish()
        else:
            self.turn(self.at + 1)

    def backward(self):
        self.turn(self.at - 1)

    def hello(self):
        self.body.addWidget(language_box(lambda: self.turn(0)))
        self.body.addWidget(label(_("w_hello_text")))

    def computer(self):
        self.disk, self.net = label(_("checking")), label("")
        self.redo = button(_("again"), self.look)
        for w in (self.disk, self.net):
            self.body.addWidget(w)
        self.body.addLayout(row(self.redo, None))
        QtCore.QTimer.singleShot(0, self.look)

    def look(self):
        self.more.setEnabled(False)
        self.redo.hide()
        w = self.win.work(lambda w: (engine.free_gb(), engine.online()))

        def end(result, error):
            gb, net = result or (0, False)
            room = gb >= engine.NEED_GB or bool(engine.engine_python())
            self.disk.setText(("✓  " + _("ok_disk", int(gb))) if room else "✗  " + _("bad_disk", int(gb), engine.NEED_GB))
            self.net.setText("✓  " + _("ok_net") if net else "✗  " + _("bad_net"))
            self.more.setEnabled(room and net)
            self.redo.setVisible(not (room and net))
        w.ended.connect(end)
        w.start()

    def assistant(self):
        self.body.addWidget(label(_("w_assistant_text")))
        box = AssistantBox(self.win)
        box.changed.connect(lambda: self.more.setEnabled(box.state == "ready"))
        self.more.setEnabled(box.state == "ready")
        self.body.addWidget(box)

    def privacy(self):
        self.body.addWidget(label(_("w_privacy_text")))
        self.body.addLayout(row(button(_("licence"), lambda: QtGui.QDesktopServices.openUrl(QtCore.QUrl(LICENCE))), None))
        yes = QtWidgets.QCheckBox(_("understood"))
        yes.setChecked(bool(settings.get("understood")))
        self.more.setEnabled(yes.isChecked())
        yes.toggled.connect(lambda on: (keep(understood=on), self.more.setEnabled(on)))
        self.body.addWidget(yes)

    def engine(self):
        self.body.addWidget(label(_("w_engine_text")))
        box = EngineBox(self.win)
        box.changed.connect(lambda: self.more.setEnabled(box.done))
        self.more.setEnabled(box.done)
        self.body.addWidget(box)

    def done(self):
        self.body.addWidget(label(_("w_done_text")))
        self.more.setText(_("try_example"))
        self.body.addLayout(row(button(_("skip"), lambda: (keep(set_up=True), self.win.go_home())), None))

    def finish(self):
        keep(set_up=True)
        self.win.start(engine.sort_files([HERE / "tests/sample.csv"]), None)


class Update(Page):
    """A newer app with an older engine: only what changed is fetched."""

    def __init__(self, win):
        super().__init__(win, _("w_update"), 640)
        area, col = scrolled()
        self.col.addWidget(area, 1)
        col.addWidget(label(_("w_engine_text")))
        box = EngineBox(win)
        col.addWidget(box)
        col.addStretch(1)
        go = button(_("next"), win.go_home, True)
        go.setEnabled(False)
        box.changed.connect(lambda: go.setEnabled(box.done))
        self.col.addLayout(row(None, go))


def language_box(after):
    box = QtWidgets.QComboBox()
    box.setAccessibleName(_("language"))
    for code, name in LANGS.items():
        box.addItem(name, code)
    box.setCurrentIndex(ORDER.index(lang()))
    box.activated.connect(lambda i: (keep(lang=box.itemData(i)), after()))
    return box


def theme():
    return settings.get("theme") if settings.get("theme") in THEMES else "SAUGE"


class Settings(Page):
    def __init__(self, win):
        super().__init__(win, _("settings"), 640)
        colours = QtWidgets.QComboBox()
        colours.setAccessibleName(_("colours"))
        for k in THEMES:
            colours.addItem(_(k), k)
        colours.setCurrentIndex(list(THEMES).index(theme()))
        colours.activated.connect(lambda i: (keep(theme=colours.itemData(i)), win.paint()))
        area, col = scrolled()
        self.col.addWidget(area, 1)
        for key, w in (("assistant", AssistantBox(win)),
                       ("language", language_box(lambda: win.show_page(Settings(win)))), ("colours", colours)):
            col.addWidget(label(_(key), "head"))
            col.addWidget(w)
        col.addStretch(1)
        self.col.addLayout(row(button(_("back"), win.go_home), None,
                               button(_("check_install"), lambda: win.show_page(Wizard(win, 1)))))


def drawn(name, colour, points):
    """A small line drawing for the style sheet, which only takes files."""
    folder = engine.home() / "drawn"
    folder.mkdir(parents=True, exist_ok=True)
    f = folder / f"{name}-{colour[1:]}.png"
    if not f.exists():
        pix = QtGui.QPixmap(48, 48)
        pix.fill(Qt.transparent)
        p = QtGui.QPainter(pix)
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        p.setPen(QtGui.QPen(QtGui.QColor(colour), 6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPolyline(QtGui.QPolygonF([QtCore.QPointF(*q) for q in points]))
        p.end()
        pix.save(str(f))
    return f.as_posix()


def tick(colour):
    return drawn("tick", colour, ((10, 25), (20, 35), (38, 14)))


def arrow(colour):
    return drawn("arrow", colour, ((10, 17), (24, 31), (38, 17)))


class Window(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Academic Audit")
        self.resize(1000, 740)
        self.setMinimumSize(620, 520)
        self.works = []
        self.paint()
        if not settings.get("set_up"):
            self.show_page(Wizard(self))
        elif engine.outdated():
            self.show_page(Update(self))
        else:
            self.go_home()

    def paint(self):
        bg, fg, accent, on, card, press = THEMES[theme()]
        line = QtGui.QColor(fg)
        line = f"rgba({line.red()},{line.green()},{line.blue()},%s)"
        self.setStyleSheet(f"""
            * {{ font-family: Roboto; font-size: 15px; color: {fg}; }}
            QMainWindow, QScrollArea, QScrollArea > QWidget > QWidget, QDialog {{ background: {bg}; }}
            QLabel#title {{ font-size: 27px; font-weight: 300; }}
            QLabel#big {{ font-size: 21px; }}
            QLabel#head {{ font-size: 17px; font-weight: 500; margin-top: 8px; }}
            QLabel#step {{ font-size: 16px; padding: 4px 0; }}
            QLabel#dim {{ color: {line % 0.75}; }}
            QLabel#warn {{ font-weight: 500; }}
            QFrame#drop {{ background: {card}; border: 2px dashed {accent}; border-radius: 14px; }}
            QFrame#card, QListWidget, QTextBrowser {{ background: {card}; border: 1px solid {line % 0.18}; border-radius: 10px; }}
            QListWidget::item {{ padding: 9px 10px; border-radius: 8px; }}
            QListWidget::item:hover {{ background: {press}; }}
            QListWidget::item:selected {{ background: {accent}; color: {on}; }}
            QListWidget::item:disabled {{ background: transparent; color: {fg}; }}
            QTextBrowser {{ padding: 12px; }}
            QPushButton, QComboBox, QLineEdit {{ background: {card}; border: 1px solid {line % 0.35}; border-radius: 9px; padding: 8px 16px; }}
            QPushButton:hover, QComboBox:hover {{ background: {press}; }}
            QPushButton:focus, QComboBox:focus, QLineEdit:focus, QListWidget:focus {{ border: 2px solid {accent}; }}
            QPushButton#main {{ background: {accent}; color: {on}; border: 1px solid {accent}; font-weight: 500; }}
            QPushButton#main:focus {{ border: 2px solid {fg}; }}
            QPushButton:disabled, QPushButton#main:disabled {{ background: transparent; color: {line % 0.45}; border-color: {line % 0.2}; }}
            QComboBox QAbstractItemView {{ background: {card}; selection-background-color: {accent}; selection-color: {on}; }}
            QProgressBar {{ background: {card}; border: 1px solid {line % 0.2}; border-radius: 5px; max-height: 9px; }}
            QProgressBar::chunk {{ background: {accent}; border-radius: 4px; }}
            QRadioButton::indicator, QCheckBox::indicator {{ width: 16px; height: 16px; border: 2px solid {fg}; background: {card}; }}
            QRadioButton::indicator {{ border-radius: 10px; }}
            QCheckBox::indicator {{ border-radius: 4px; }}
            QRadioButton::indicator:checked {{ background: qradialgradient(cx:.5, cy:.5, radius:.5, fx:.5, fy:.5,
                stop:0 {accent}, stop:.55 {accent}, stop:.65 {card}, stop:1 {card}); border-color: {accent}; }}
            QCheckBox::indicator:checked {{ background: {accent}; border-color: {accent}; image: url("{tick(on)}"); }}
            QRadioButton:focus, QCheckBox:focus {{ text-decoration: underline; }}
            QComboBox {{ padding-right: 34px; }}
            QComboBox::drop-down {{ border: none; width: 30px; }}
            QComboBox::down-arrow {{ image: url("{arrow(fg)}"); width: 12px; height: 12px; }}
            QScrollBar {{ background: transparent; border: none; }}
            QScrollBar:vertical {{ width: 10px; }}
            QScrollBar:horizontal {{ height: 10px; }}
            QScrollBar::handle {{ background: {line % 0.35}; border-radius: 4px; min-height: 30px; min-width: 30px; }}
            QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
            QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
            QSplitter::handle {{ background: transparent; width: 10px; }}""")

    def work(self, job):
        w = Work(self, job)
        self.works.append(w)
        w.finished.connect(lambda: self.works.remove(w))
        return w

    def show_page(self, page):
        self.setCentralWidget(page)                # deletes the page before it

    def go_home(self):
        self.show_page(Home(self))

    def take_files(self, names):
        files = engine.sort_files(names)
        if files:
            self.show_page(Files(self, files))

    def start(self, files, who):
        self.show_page(Progress(self, files, who))

    def show_report(self, case, report):
        self.show_page(Report(self, case, report))

    def closeEvent(self, e):
        for w in list(self.works):
            w.stop()
        for w in list(self.works):
            w.wait(5000)
        e.accept()


def self_test(to):
    """academic-audit --self-test REPORT: on this very system, the real engine is installed (or checked), an invented
    case goes through every check that needs no assistant, and its report is shown and printed. For the builds."""
    lines, t0 = [], time.time()

    def say(text):
        lines.append(f"{time.time() - t0:5.0f} s  {text}")
        print(lines[-1], flush=True)
    code = 1
    try:
        say(f"Academic Audit {VERSION}, {sys.platform}, Python {sys.version.split()[0]}, Qt {QtCore.QT_VERSION_STR}")
        app = QtWidgets.QApplication(sys.argv[:1])
        win = Window()
        win.show()
        app.processEvents()
        engine.install(engine.Runner(), say, lambda t: None)
        files = engine.sort_files([HERE / "tests/sample.pdf", HERE / "tests/sample.csv"])
        case, run = engine.make_case(files), engine.Runner()
        report = engine.review(case, files, None, "English", run, say, lambda t: None)
        for c in report["coverage"]:
            say(f"{c['check']}: {c['state']} {c['why'][:300]}")
        kinds = {i["kind"] for i in report["items"]}
        say(f"found: {sorted(kinds)}")
        # the paper's reviewer does its sums in a closed room, which every system builds its own way
        got, out = run.run([engine.engine_python(), HERE / "adapters/calculator.py", case], timeout=120)
        room = json.loads(out.strip().splitlines()[-1])
        say(f"calculator: {room}")
        assert not (room.get("network") or room.get("writes_outside")), room
        assert room.get("calculates") or sys.platform != "darwin" and room["sandbox"] == "none", room
        win.show_report(case, report)
        app.processEvents()
        save_pdf(report, "self-test", str(case / "report.pdf"), case)
        assert (case / "report.pdf").stat().st_size > 5000
        assert {"copied_block", "statcheck"} <= kinds, kinds
        assert not [c for c in report["coverage"] if c["state"] in ("failed", "absent", "stopped")], report["coverage"]
        win.close()
        say("everything works")
        code = 0
    except Exception as e:
        import traceback
        say("FAILED " + traceback.format_exc() + getattr(e, "details", "")[-4000:])
    if to != "-":
        Path(to).write_text("\n".join(lines) + "\n", "utf-8")
    return code


def main():
    if "--self-test" in sys.argv[1:]:
        return self_test(sys.argv[-1])
    app = QtWidgets.QApplication(sys.argv)
    app.setApplicationName("Academic Audit")
    app.setDesktopFileName("academic-audit")
    icon = HERE / "packaging/academic-audit.svg"
    app.setWindowIcon(QtGui.QIcon.fromTheme("academic-audit", QtGui.QIcon(str(icon))))
    for f in (HERE / "packaging/fonts").glob("*.ttf"):
        QtGui.QFontDatabase.addApplicationFont(str(f))
    win = Window()
    win.show()
    if len(sys.argv) > 1:
        win.take_files([a for a in sys.argv[1:] if os.path.exists(a)])
    return app.exec_()


if __name__ == "__main__":
    QtWidgets.QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QtWidgets.QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    sys.exit(main())
