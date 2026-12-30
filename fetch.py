"""From a DOI, a link or a PubMed number to a folder with the paper and its supplements.

In order: PubMed Central's open archive (meant for programs), the publisher's own page, legal copies known to OpenAlex, and
the data deposits that the paper names. A refusal is taken as an answer: no detour, no disguise, no second attempt. What the
paper announces and what was obtained are compared, so that a missing supplement is said. Only the DOI leaves the computer.
"""
from __future__ import annotations

import hashlib
import html
import ipaddress
import json
import re
import shutil
import time
import urllib.error
import urllib.parse
from pathlib import Path

import engine

ARCHIVE = "https://pmc-oa-opendata.s3.amazonaws.com/"
MOST, ALL, PAGE = 80_000_000, 400_000_000, 12_000_000         # bytes: one file, everything, one web page
READABLE = engine.DATA | engine.TEXT | engine.FIGURE | {".pdf", ".xml", ".zip", ".txt"}
DOI = re.compile(r"10\.\d{4,9}/[^\s\"<>?#&]+", re.I)


class Refused(Exception):
    """refused | missing | too_large | offline"""


def understand(text: str) -> tuple[str, str] | None:
    """("doi" | "pmcid" | "pmid" | "page", value) of what the person pasted."""
    text = urllib.parse.unquote(text.strip())
    if m := DOI.search(text):
        doi = m[0].rstrip(".,;:)]}'\u201d\u00bb")
        if doi.count("(") > doi.count(")"):                     # 10.1016/S0140-6736(26)00918-9 keeps its own
            doi += ")" * (doi.count("(") - doi.count(")"))
        doi = re.sub(r"(?i)(/(full|fulltext|abstract|pdf|epdf|meta|html)|\.full(\.pdf|\.html)?|\.pdf|v\d+(\.full.*|\.supplementary.*)?(?<=.))$", "", doi) \
            if "://" in text else doi
        if doi.startswith("10.1101/"):                          # a preprint's versions share one DOI
            doi = re.sub(r"v\d+$", "", doi)
        return "doi", doi.lower()
    if m := re.search(r"\bPMC\s?(\d{4,9})\b", text, re.I):
        return "pmcid", "PMC" + m[1]
    if m := re.search(r"nature\.com/articles/([\w.-]+)", text):
        return "doi", "10.1038/" + m[1].removesuffix(".pdf").lower()
    if m := re.search(r"elifesciences\.org/articles/(\d+)", text):
        return "doi", "10.7554/elife." + m[1]
    if m := re.search(r"(?:pubmed\D{0,30}|pmid\D{0,4}|^)(\d{6,9})/?$", text, re.I):
        return "pmid", m[1]
    if m := re.search(r"PII?S?/?S?(\d{4}-?\d{3}[\dXx])(\(\d\d\)\d{5}-[\dXx])", text):        # The Lancet and other Elsevier links
        return "doi", f"10.1016/s{m[1]}{m[2]}".lower()
    if re.match(r"https://\S+$", text):
        return "page", text
    return None


def own_doi(page: str) -> str:
    """The DOI that a page gives as its own: the tag must be named so. Its references carry DOIs too, of other papers."""
    for name in ("citation_doi", "prism.doi", "publication_doi", "dc.identifier"):
        for tag in re.findall(r"<meta\b[^>]*>", page, re.I):
            a = {k.lower(): html.unescape(v[1:-1]) for k, v in re.findall(r"([\w:.-]+)\s*=\s*(\"[^\"]*\"|'[^']*')", tag)}
            m = DOI.fullmatch(re.sub(r"(?i)^(doi:|https?://(dx\.)?doi\.org/)", "", a.get("content", "").strip()))
            if (a.get("name") or a.get("property") or "").lower() == name and m:
                return m[0].lower()
    return ""


def _allowed(url: str) -> bool:
    """Public https addresses alone: a page must not send the program into the home network."""
    u = urllib.parse.urlsplit(url)
    host = (u.hostname or "").lower()
    if u.scheme != "https" or "." not in host or host.endswith((".local", ".lan", ".internal", ".home")):
        return False
    try:
        ipaddress.ip_address(host)
        return False
    except ValueError:
        return True


class Web:
    def __init__(self, run):
        self.run, self.total = run, 0

    def get(self, url: str, most: int, to: Path | None = None):
        """(bytes or path, final address, kind)"""
        import urllib.request
        if self.run.stopped.is_set():
            raise engine.Stopped
        if not _allowed(url):
            raise Refused("missing")
        url = urllib.parse.quote(url, safe="%/:=&?~#+!$,;'@()*[]")
        q = urllib.request.Request(url, headers={"User-Agent": "academic-audit", "Accept": "*/*"})
        try:
            with engine._open(q, 40) as r:
                if not _allowed(r.url):
                    raise Refused("missing")
                if int(r.headers.get("Content-Length") or 0) > most or self.total > ALL:
                    raise Refused("too_large")
                got, out = 0, open(to, "wb") if to else bytearray()
                try:
                    while block := r.read(1 << 17):
                        if self.run.stopped.is_set():
                            raise engine.Stopped
                        got += len(block)
                        if got > most:
                            raise Refused("too_large")
                        out.write(block) if to else out.extend(block)
                finally:
                    if to:
                        out.close()
                self.total += got if to else 0
                return (to or bytes(out)), r.url, r.headers.get("Content-Type", "")
        except urllib.error.HTTPError as e:
            raise Refused("missing" if e.code in (404, 410) else "refused")
        except (OSError, ValueError) as e:
            raise Refused("refused" if isinstance(e, ValueError) else "offline")

    def json(self, url: str) -> dict:
        try:
            return json.loads(self.get(url, PAGE)[0])
        except (Refused, ValueError):
            return {}


def _name(text: str) -> str:
    text = re.sub(r"[^\w.() -]+", "_", Path(urllib.parse.unquote(text).replace("\\", "/")).name).strip(" ._")
    return text[-120:] or "file"


def _true(p: Path) -> bool:
    """A page that says "sign in" is not the file it was asked for."""
    start = p.open("rb").read(600)
    kind = p.suffix.lower()
    if kind == ".pdf":
        return b"%PDF" in start
    if kind in (".xlsx", ".xlsm", ".docx", ".pptx", ".zip", ".prism"):
        return start[:2] == b"PK"
    return kind in (".html", ".htm", ".xml") or not re.match(rb"\s*(<!doctype html|<html)", start, re.I)


class Paper(dict):
    """doi, title, journal, year, retracted, page, files: [{name, kind, state, path, from}]"""

    def add(self, name, kind, state, path=None, source="", note=""):
        self["files"].append({"name": name, "kind": kind, "state": state, "path": str(path) if path else "", "from": source, "note": note})

    def has(self, kind):
        return any(f["kind"] == kind and f["state"] == "found" for f in self["files"])


def fetch(text: str, to: Path, run, tell) -> Paper:
    what = understand(text)
    if not what:
        raise engine.Failed("doi_unclear", text[:200])
    web, p = Web(run), Paper(doi="", title="", journal="", year="", retracted=False, page="", files=[])
    for old in to.parent.glob("[0-9]*") if to.parent.name == "fetched" else ():    # the reports keep their own copies
        if old.is_dir() and time.time() - old.stat().st_mtime > 7 * 86400:
            shutil.rmtree(old, ignore_errors=True)
    to.mkdir(parents=True, exist_ok=True)
    tell("get_who")
    if what[0] == "page":                                       # an article's page names its DOI for machines
        try:
            page = web.get(what[1], PAGE)[0].decode("utf-8", "replace")
        except Refused:
            page = ""
        own = own_doi(page)
        if not own:
            raise engine.Failed("doi_page", text[:200])
        what = ("doi", own)
    pmcid = _identify(web, p, *what)
    if not p["title"]:
        raise engine.Failed("doi_unknown" if engine.online() else "doi_offline", text[:200])
    p["page"] = f"https://doi.org/{p['doi']}" if p["doi"] else f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/"
    stem = _name(p["doi"].split("/", 1)[-1] if p["doi"] else pmcid).removesuffix(".pdf")
    xml = ""
    if pmcid:
        tell("get_archive")
        xml = _archive(web, p, pmcid, stem, to)
    known = bool(xml)                                           # the archive's text names every supplement
    wanted = [f for f in p["files"] if f["state"] != "found"]
    if p["doi"] and (not p.has("article") or not known or wanted):
        tell("get_publisher")
        _publisher(web, p, stem, to, known)
    if p["doi"] and not p.has("article"):
        tell("get_copies")
        _copies(web, p, stem, to)
    if not p.has("article"):
        p["files"] = [f for f in p["files"] if f["kind"] != "article"]
        p["files"].insert(0, {"name": stem + ".pdf", "kind": "article", "state": "refused", "path": "", "from": "", "note": ""})
    if xml:
        tell("get_deposits")
        _deposits(web, p, xml, to)
    p["listed"] = known or p.get("listed", False)
    return p


def _identify(web, p, kind, value) -> str:
    q = {"doi": f'DOI:"{value}"', "pmid": f"EXT_ID:{value} AND SRC:MED", "pmcid": f"PMCID:{value}"}[kind]
    got = web.json("https://www.ebi.ac.uk/europepmc/webservices/rest/search?format=json&resultType=core&query="
                   + urllib.parse.quote(q, safe="")).get("resultList", {}).get("result") or [{}]
    r = next((x for x in got if kind != "doi" or (x.get("doi") or "").lower() == value), {})
    ids = (web.json("https://pmc.ncbi.nlm.nih.gov/tools/idconv/api/v1/articles/?format=json&ids=" + urllib.parse.quote(value, safe=""))
           .get("records") or [{}])[0]
    p["doi"] = value if kind == "doi" else (r.get("doi") or ids.get("doi") or "").lower()
    if p["doi"]:
        c = web.json("https://api.crossref.org/works/" + urllib.parse.quote(p["doi"], safe="")).get("message", {})
        p["title"] = " ".join(html.unescape(re.sub(r"<[^>]+>", "", (c.get("title") or [""])[0])).split())
        p["journal"] = html.unescape((c.get("container-title") or [""])[0])
        p["year"] = str(((c.get("issued") or {}).get("date-parts") or [[""]])[0][0] or "")
        p["retracted"] = any(u.get("type") in ("retraction", "withdrawal", "removal") for u in c.get("updated-by") or [])
    p["title"] = p["title"] or html.unescape(re.sub(r"<[^>]+>", "", r.get("title") or "")).rstrip(".")
    p["journal"] = p["journal"] or ((r.get("journalInfo") or {}).get("journal") or {}).get("title", "")
    p["year"] = p["year"] or str(r.get("pubYear") or "")
    p["retracted"] |= "retracted publication" in str(r.get("pubTypeList", "")).lower()
    return r.get("pmcid") or ids.get("pmcid") or (value if kind == "pmcid" else "")


def _save(web, p, url, name, kind, to, source, md5="", note="") -> bool:
    while (to / name).exists():
        name = "_" + name
    path = to / name
    try:
        web.get(url, MOST, path)
        if not _true(path) or md5 and hashlib.md5(path.read_bytes()).hexdigest() != md5:
            raise Refused("refused")
    except Refused as e:
        path.unlink(missing_ok=True)
        p.add(name, kind, "refused" if str(e) == "offline" else str(e), source=source)
        return False
    except engine.Stopped:
        path.unlink(missing_ok=True)
        raise
    p.add(name, kind, "found", path, source, note)
    return True


def _archive(web, p, pmcid, stem, to) -> str:
    try:
        listing = web.get(f"{ARCHIVE}?list-type=2&prefix={pmcid}.", PAGE)[0].decode("utf-8", "replace")
    except Refused:
        return ""
    keys = [html.unescape(k) for k in re.findall(r"<Key>([^<]+)</Key>", listing)]
    versions = [int(m[1]) for k in keys if (m := re.match(pmcid + r"\.(\d+)/", k))]
    if not versions:
        return ""
    base = f"{pmcid}.{max(versions)}"
    facts = web.json(f"{ARCHIVE}{base}/{base}.json")
    p["retracted"] |= bool(facts.get("is_retracted"))
    p["title"] = p["title"] or facts.get("title") or ""
    sums = {m[1]: m[2] for u in [*(facts.get("media_urls") or []), facts.get("pdf_url") or "", facts.get("xml_url") or ""]
            if (m := re.search(r"/([^/?]+)\?md5=(\w+)", u))}
    here = {k.split("/", 1)[1]: k for k in keys if k.startswith(base + "/")}
    note = "manuscript" if facts.get("is_manuscript") else ""
    for end in (".pdf", ".xml"):
        if base + end in here:
            _save(web, p, ARCHIVE + here[base + end], stem + end, "article", to, "PubMed Central", sums.get(base + end, ""), note)
    text = ""
    if (to / (stem + ".xml")).is_file():
        text = (to / (stem + ".xml")).read_text("utf-8", "replace")
    if not re.search(r"<body[ >]", text):                       # a notice without the text would pass for the paper
        for f in [f for f in p["files"] if f["name"] == stem + ".xml"]:
            p["files"].remove(f)
            Path(f["path"]).unlink(missing_ok=True)
    for name in announced(text):
        real = next((k for k in here if k.lower() == name.lower()), None)
        if real:
            _save(web, p, ARCHIVE + here[real], _name(real), "supplement", to, "PubMed Central", sums.get(real, ""))
        else:
            p.add(_name(name), "supplement", "missing", source="PubMed Central")
    return text


def announced(xml: str) -> list[str]:
    """The supplementary files that the archive's text of a paper names, figures of the paper itself aside."""
    out = re.findall(r"<(?:inline-)?supplementary-material\b[^>]*?xlink:href=\"([^\"]+)\"", xml)
    for block in re.findall(r"<supplementary-material\b.*?</supplementary-material>", xml, re.S):
        out += re.findall(r"<(?:media|graphic)\b[^>]*?xlink:href=\"([^\"]+)\"", block)
    out += re.findall(r"<media\b[^>]*?xlink:href=\"([^\"]+)\"", xml)
    return [html.unescape(x) for x in dict.fromkeys(out) if re.search(r"\.\w{2,5}$", x) and "://" not in x]


#: What supplement links look like at the large publishers.
LINKS = re.compile(r"static-content\.springer\.com/esm/|type=supplementary|/article/10\.3390/[^/]+/s\d+$|/s\d+(\?version=\d+)?$|[/-]mmc\d+\.\w+|DC\d+/embed|"
                   r"/suppl(ementary)?[_/-]?(file|material|data|info)?.*\.\w{3,5}($|\?)|downloadSupplement|/doi/suppl/.+/suppl_file/|supplementary[^/]*\.(pdf|docx?|xlsx?|csv|zip)", re.I)


def _publisher(web, p, stem, to, known) -> None:
    try:
        page, url, _ = web.get("https://doi.org/" + p["doi"], PAGE)
    except Refused:
        return
    page = page.decode("utf-8", "replace")
    if not p.has("article"):
        pdf = re.search(r"<meta[^>]+name=[\"']citation_pdf_url[\"'][^>]+content=[\"']([^\"']+)", page) or \
            re.search(r"<meta[^>]+content=[\"']([^\"']+)[\"'][^>]+name=[\"']citation_pdf_url", page)
        if pdf:
            time.sleep(1)
            _save(web, p, urllib.parse.urljoin(url, html.unescape(pdf[1])), stem + ".pdf", "article", to, _host(url))
    links = {}
    for m in re.finditer(r"<a\b[^>]*?href=[\"']([^\"'#]+)[\"']", page):
        link = urllib.parse.urljoin(url, html.unescape(m[1]))
        if LINKS.search(link) and "scholar.google" not in link and _allowed(link):
            links.setdefault(link, _name(urllib.parse.urlsplit(link).path))
    p["listed"] = bool(links)
    lost = [f for f in p["files"] if f["kind"] == "supplement" and f["state"] != "found"]
    for link, name in list(links.items())[:40]:
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(link).query).get("id", [""])[0]
        if q and "." not in name:
            name = _name(q.rsplit("/", 1)[-1])
        if known:                                               # only what the archive lacked
            hit = next((f for f in lost if Path(f["name"]).stem.lower() == Path(name).stem.lower() or f["name"].lower() in link.lower()), None)
            if not hit:
                continue
            p["files"].remove(hit)
            lost.remove(hit)
            name = hit["name"]
        time.sleep(1)
        if _save(web, p, link, name, "supplement", to, _host(url)):
            _suffix(p["files"][-1])


KINDS = ((b"%PDF", ".pdf"), (b"PCFF", ".pzf"), (b"\x89PNG", ".png"), (b"\xff\xd8\xff", ".jpg"), (b"II*\0", ".tif"), (b"MM\0*", ".tif"))


def _suffix(f) -> None:
    """Some links hide the kind of file: it is read from the file itself."""
    path = Path(f["path"])
    if path.suffix.lower() in READABLE:
        return
    start, kind = path.open("rb").read(8), ""
    kind = next((k for s, k in KINDS if start.startswith(s)), "")
    if start[:2] == b"PK":
        import zipfile
        try:
            names = zipfile.ZipFile(path).namelist()
            kind = ".docx" if "word/document.xml" in names else ".xlsx" if "xl/workbook.xml" in names else ".zip"
        except zipfile.BadZipFile:
            return
    if kind:
        f["name"] = path.name + kind
        f["path"] = str(path.replace(path.with_name(f["name"])))


def _host(url) -> str:
    return (urllib.parse.urlsplit(url).hostname or "").removeprefix("www.")


def _copies(web, p, stem, to) -> None:
    d = web.json("https://api.openalex.org/works/doi:" + urllib.parse.quote(p["doi"], safe="/().-;:"))
    order = {"publishedVersion": 0, "acceptedVersion": 1}
    places = sorted((x for x in d.get("locations") or [] if x.get("pdf_url")), key=lambda x: order.get(x.get("version"), 2))
    for x in places[:4]:
        note = {0: "", 1: "manuscript"}.get(order.get(x.get("version"), 2), "preprint")
        p["files"] = [f for f in p["files"] if f["kind"] != "article"]
        time.sleep(.5)
        if _save(web, p, x["pdf_url"].replace("http://", "https://"), stem + ".pdf", "article", to, _host(x["pdf_url"]), note=note):
            return


def _deposits(web, p, xml, to) -> None:
    """Data deposits named in the paper itself; those in the list of references are other people's."""
    body = re.sub(r"<ref-list\b.*?</ref-list>", " ", xml, flags=re.S)
    found = dict.fromkeys(("zenodo", m) for m in re.findall(r"10\.5281/zenodo\.(\d+)", body))
    found |= dict.fromkeys(("figshare", m) for m in re.findall(r"10\.6084/m9\.figshare\.(?:c\.)?(\d+)", body))
    found |= dict.fromkeys(("osf", m.lower()) for m in re.findall(r"osf\.io/([a-z0-9]{5})\b", body, re.I))
    found |= dict.fromkeys(("dryad", m) for m in re.findall(r"(10\.5061/dryad\.[\w.]*\w)", body))
    for place, n in list(found)[:5]:
        files = _deposit_files(web, place, n)
        if not files:
            p.add(f"{place} {n}", "supplement", "missing", source=place)
        for name, size, url in files[:40]:
            if Path(name).suffix.lower() not in READABLE:
                continue                                        # raw images, code, sequences: nothing here reads them
            if size and size > MOST:
                p.add(_name(name), "supplement", "too_large", source=place)
                continue
            time.sleep(.5)
            _save(web, p, url, _name(name), "supplement", to, place)


def _deposit_files(web, place, n) -> list[tuple]:
    if place == "zenodo":
        return [(f.get("key", ""), f.get("size"), (f.get("links") or {}).get("self", ""))
                for f in web.json(f"https://zenodo.org/api/records/{n}").get("files") or []]
    if place == "figshare":
        return [(f.get("name", ""), f.get("size"), f.get("download_url", ""))
                for f in web.json(f"https://api.figshare.com/v2/articles/{n}").get("files") or []]
    if place == "osf":
        out, look = [], [f"https://api.osf.io/v2/nodes/{n}/files/osfstorage/"]
        for _ in range(12):                                     # folders, a few of them
            if not look:
                break
            for x in web.json(look.pop(0)).get("data") or []:
                a = x.get("attributes") or {}
                if a.get("kind") == "folder":
                    look.append(x["relationships"]["files"]["links"]["related"]["href"])
                else:
                    out.append((a.get("name", ""), a.get("size"), (x.get("links") or {}).get("download", "")))
        return out
    return []                                                   # Dryad wants an account for downloads


def files_of(p: Paper, more: list[dict] = ()) -> list[dict]:
    """The window's list of files, each with the role it has in the paper."""
    out = []
    for f in p["files"]:
        if f["state"] != "found":
            continue
        for x in engine.sort_files([f["path"]]):
            x["sure"] = f["kind"] == "article"
            x["role"] = "article" if f["kind"] == "article" else "supplement" if x["role"] == "article" else x["role"]
            out.append(x)
    have = any(x["role"] == "article" for x in out)
    for x in more:
        x = dict(x)
        if x["role"] == "article" and have:
            x["role"] = "supplement"
        out.append(x)
    return out


def still_missing(p: Paper, more: list[dict] = ()) -> list[str]:
    plain = lambda n: re.sub(r"\s*\(\d+\)$", "", Path(n).stem).lower()
    given = {plain(x["name"]) for x in more}
    article = any(x["role"] == "article" for x in more)
    return [f["name"] for f in p["files"] if f["state"] != "found" and plain(f["name"]) not in given
            and not (f["kind"] == "article" and article)]
