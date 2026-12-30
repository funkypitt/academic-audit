"""Fetching by DOI, without the internet: a small false web answers. What was pasted, what is found, what is refused."""
import hashlib
import io
import json
import sys
import tempfile
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import engine
import fetch

for text, want in {
    "doi:10.1371/journal.pone.0278282.": ("doi", "10.1371/journal.pone.0278282"),
    "https://www.thelancet.com/journals/lancet/article/PIIS0140-6736(26)00918-9/fulltext": ("doi", "10.1016/s0140-6736(26)00918-9"),
    "(see 10.1000/abc(12)3)": ("doi", "10.1000/abc(12)3"),
    "https://www.medrxiv.org/content/10.1101/2021.08.19.21262275v1.full.pdf": ("doi", "10.1101/2021.08.19.21262275"),
    "10.1101/2021.08.19.21262275v2": ("doi", "10.1101/2021.08.19.21262275"),
    "https://www.nejm.org/doi/full/10.1056/NEJMoa2115869?query=x": ("doi", "10.1056/nejmoa2115869"),
    "https://www.nature.com/articles/s41467-020-20568-4.pdf": ("doi", "10.1038/s41467-020-20568-4"),
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC9731457/": ("pmcid", "PMC9731457"),
    "https://pubmed.ncbi.nlm.nih.gov/32574165/": ("pmid", "32574165"), "32574165": ("pmid", "32574165"),
    "https://www.mdpi.com/2072-6643/16/7/1037": ("page", "https://www.mdpi.com/2072-6643/16/7/1037"),
    "https://elifesciences.org/articles/00013": ("doi", "10.7554/elife.00013"), "hello": None, "2020": None}.items():
    assert fetch.understand(text) == want, (text, fetch.understand(text))
for bad in ("http://a.org/x", "https://192.168.1.1/x", "https://localhost/x", "https://nas.local/x", "file:///etc/passwd", "https://[::1]/"):
    assert not fetch._allowed(bad), bad

# a page's own DOI, never one of its references (it happened: another paper was fetched)
PAGE = """<meta name="citation_reference" content="citation_title=Other; citation_doi=10.1001/other.1">
<meta name="citation_doi" content="10.3390/own1"><a href="/2072/s1?version=1">S1</a><a href="https://doi.org/10.1001/other.1">x</a>
<a href="https://192.168.0.9/suppl/file.pdf">home</a><meta name="citation_pdf_url" content="https://pub.org/p.pdf">"""
assert fetch.own_doi(PAGE) == "10.3390/own1" and fetch.own_doi(PAGE.replace("citation_doi\"", "x\"")) == ""

A = fetch.ARCHIVE
XML = """<article><body><p>Text. Data: https://doi.org/10.5281/zenodo.77</p>
<supplementary-material id="s1"><media xlink:href="p.s001.csv"/></supplementary-material>
<supplementary-material id="s2"><media xlink:href="p.s002.pdf"/></supplementary-material><fig><graphic xlink:href="p.g001.jpg"/></fig></body>
<back><ref-list><ref>10.5281/zenodo.99</ref></ref-list></back></article>""".encode()
PDF = b"%PDF-1.4 paper"
WEB = {
    "crossref": {"message": {"title": ["A <i>fine</i> paper"], "container-title": ["J"], "issued": {"date-parts": [[2021]]},
                             "updated-by": [{"type": "retraction"}]}},
    "idconv": {"records": [{"pmcid": "PMC1234", "doi": "10.1000/a"}]},
    f"{A}?list": "".join(f"<Key>PMC1234.{v}/{n}</Key>" for v, n in ((1, "PMC1234.1.pdf"), (2, "PMC1234.2.pdf"), (2, "PMC1234.2.xml"),
                                                                    (2, "p.s001.csv"), (2, "p.g001.jpg"))).encode(),
    f"{A}PMC1234.2/PMC1234.2.json": {"pdf_url": "s3://x/PMC1234.2.pdf?md5=" + hashlib.md5(PDF).hexdigest()},
    f"{A}PMC1234.2/PMC1234.2.pdf": PDF, f"{A}PMC1234.2/PMC1234.2.xml": XML, f"{A}PMC1234.2/p.s001.csv": b"a,b\n1,2\n",
    "https://doi.org/10.1000/a": b'<a href="https://pub.org/suppl/p.s002.pdf">S2</a><a href="https://pub.org/suppl/p.s001.pdf">S1</a>',
    "https://pub.org/suppl/p.s002.pdf": b"<!DOCTYPE html><html>Please sign in",
    "zenodo.org/api/records/77": {"files": [{"key": "raw.csv", "size": 9, "links": {"self": "https://zenodo.org/raw.csv"}},
                                            {"key": "scan.czi", "size": 9, "links": {"self": "https://zenodo.org/scan.czi"}}]},
    "https://zenodo.org/raw.csv": b"c\n3\n"}
asked = []


class Answer(io.BytesIO):
    def __init__(self, data, url):
        super().__init__(data if isinstance(data, bytes) else json.dumps(data).encode())
        self.url, self.headers = url, {}


def false_web(q, timeout):
    if isinstance(q, str):                             # "are we online?"
        return Answer(b"yes", q)
    asked.append(q.full_url)
    for k, v in WEB.items():
        if q.full_url.startswith(k) or not k.startswith("http") and k in q.full_url:
            return Answer(v, q.full_url)
    raise urllib.error.HTTPError(q.full_url, 403, "no", {}, None)


engine._open, fetch.time.sleep = false_web, lambda s: None
got = fetch.fetch("10.1000/A", Path(tempfile.mkdtemp()), engine.Runner(), lambda k: None)
assert (got["title"], got["year"], got["retracted"], got["listed"]) == ("A fine paper", "2021", True, True), got
assert [(f["name"], f["kind"], f["state"]) for f in got["files"]] == [
    ("a.pdf", "article", "found"), ("a.xml", "article", "found"), ("p.s001.csv", "supplement", "found"),
    ("p.s002.pdf", "supplement", "refused"), ("raw.csv", "supplement", "found")], got["files"]      # a sign-in page is not a PDF
assert not any("zenodo.org/api/records/99" in u or "g001" in u or "scan.czi" in u for u in asked), asked
files = fetch.files_of(got)
assert [(f["name"], f["role"]) for f in files] == [("a.pdf", "article"), ("a.xml", "article"), ("p.s001.csv", "data"), ("raw.csv", "data")]
assert fetch.still_missing(got) == ["p.s002.pdf"] and not fetch.still_missing(got, [{"name": "p.s002 (1).pdf", "role": "supplement"}])

WEB.clear()                                            # nobody answers for this paper
WEB["crossref"] = {"message": {"title": ["Closed"]}}
got = fetch.fetch("10.1000/closed", Path(tempfile.mkdtemp()), engine.Runner(), lambda k: None)
assert [(f["kind"], f["state"]) for f in got["files"]] == [("article", "refused")] and not got["listed"] and not fetch.files_of(got)
WEB.clear()
try:
    fetch.fetch("10.1000/none", Path(tempfile.mkdtemp()), engine.Runner(), lambda k: None)
    raise AssertionError("an unknown paper must be said")
except engine.Failed as e:
    assert e.key in ("doi_unknown", "doi_offline")
print("ok")
