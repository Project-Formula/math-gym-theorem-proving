"""The only online component of the literature pipeline. No campaign or review input."""

import http.client
import json
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from datetime import date, datetime, timezone
from urllib.parse import urlencode

from harness.lean_tasks.evaluation import ROOT, read
from harness.lean_tasks.source import sha

from .answers import atomic, digest
from .release import suite_rows

ARXIV = r"[0-9]{4}\.[0-9]{4,5}(?:v[1-9][0-9]*)?"
INDEX = "export.arxiv.org"
REGISTRY = "api.crossref.org"
PAPERS = "arxiv.org"
ATOM = "{http://www.w3.org/2005/Atom}"


def topics(suite, tasks):
    if suite == "open-10-v1":
        data = read(ROOT / "research/baselines/open-10-v1/manifest.json")
        available = {
            c["id"]: (
                c["title"],
                sorted(
                    {
                        m[1]
                        for url in c["sources"]
                        if (
                            m := re.fullmatch(
                                r"https://arxiv\.org/(?:pdf|abs)/(" + ARXIV + r")(?:#page=[0-9]+)?",
                                url,
                            )
                        )
                    }
                ),
            )
            for c in data["tasks"]
        }
        requested = tasks or list(available)
        if not set(requested) <= available.keys():
            raise ValueError("Unknown open topic")
        return {t: available[t] for t in requested}, data["as_of"]
    rows = suite_rows(suite, tasks)
    return {r["id"]: (r["id"].split("/")[-1].replace("-", " "), []) for r in rows}, None


class Gateway:
    """Fixed HTTPS destinations. Never follow redirects, ambient proxies or document links."""

    def __init__(self):
        self.context = ssl.create_default_context()
        if not self.context.cert_store_stats()["x509_ca"]:
            import certifi

            self.context.load_verify_locations(cafile=certifi.where())
        self.last = None
        self.log = []

    def fetch(self, host, path):
        pdf = host == PAPERS and re.fullmatch(r"/pdf/" + ARXIV, path)
        if not (
            pdf
            or (host == INDEX and path.startswith("/api/query?"))
            or (host == REGISTRY and path.startswith("/works?"))
        ):
            raise ValueError("Unsupported literature source")
        if self.last is not None:
            time.sleep(max(0, 3.2 - (time.monotonic() - self.last)))
        self.last = time.monotonic()
        record = {
            "source": "https://" + host + path,
            "time": datetime.now(timezone.utc).isoformat(),
        }
        self.log.append(record)
        client = http.client.HTTPSConnection(host, timeout=20, context=self.context)
        limit = 12_000_000 if pdf else 1_000_000
        try:
            client.request(
                "GET",
                path,
                headers={"User-Agent": "MathGym-Literature/1.0", "Accept-Encoding": "identity"},
            )
            with client.getresponse() as reply:
                record["status"] = reply.status
                if reply.status != 200:
                    return None
                data = bytearray()
                while len(data) <= limit:
                    if time.monotonic() - self.last > 45:
                        raise TimeoutError("Literature request exceeded deadline")
                    piece = reply.read1(65536)
                    if not piece:
                        if reply.length:
                            raise OSError("Incomplete literature response")
                        record.update(bytes=len(data), sha256=sha(bytes(data)))
                        return bytes(data)
                    data.extend(piece)
                record["error"] = "too_large"
        except (OSError, http.client.HTTPException) as err:
            record["error"] = type(err).__name__
        finally:
            client.close()
        return None


def arxiv_articles(data, cutoff):
    text = data.decode("utf-8")
    if re.search(r"<!DOCTYPE|<!ENTITY", text, re.IGNORECASE):
        raise ValueError("Unexpected XML declaration")
    root = ET.fromstring(text)
    for entry in root.findall(ATOM + "entry"):
        source = entry.findtext(ATOM + "id", "")
        key = re.fullmatch(r"https?://arxiv\.org/abs/(" + ARXIV + r")", source.strip())
        if not key:
            continue
        updated = date.fromisoformat(entry.findtext(ATOM + "updated", "")[:10])
        if updated > cutoff:
            continue
        title = " ".join(entry.findtext(ATOM + "title", "").split())
        if title:
            yield {
                "source": "arxiv",
                "key": key[1],
                "title": title[:350],
                "abstract": " ".join(entry.findtext(ATOM + "summary", "").split())[:2400],
                "date": updated.isoformat(),
                "text": "",
            }


def crossref_articles(data, cutoff):
    for item in json.loads(data)["message"]["items"]:
        parts = item.get("published", {}).get("date-parts", [[]])[0]
        if not parts or len(parts) > 3:
            continue
        try:
            pub = date(*parts, *([1] * (3 - len(parts))))
        except (TypeError, ValueError):
            continue
        doi = item["DOI"]
        if (
            pub <= cutoff
            and item.get("title")
            and re.fullmatch(r"10\.[0-9]{4,9}/[!-~]{1,180}", doi)
        ):
            yield {
                "source": "crossref",
                "key": doi,
                "date": pub.isoformat(),
                "title": item["title"][0][:350],
                "abstract": "",
                "text": "",
            }


def extract(pdf):
    """Bound conversion independently of identifiers, filenames and paper contents."""
    if not pdf.startswith(b"%PDF-"):
        raise ValueError("Not a PDF")
    binary = shutil.which("pdftotext")
    if not binary:
        raise RuntimeError("Install pdftotext before preparing a full-text library")
    wrapper = """import os,resource,sys
resource.setrlimit(resource.RLIMIT_FSIZE,(4000000,4000000))
resource.setrlimit(resource.RLIMIT_CPU,(15,15))
os.execv(sys.argv[1],[sys.argv[1],'-enc','UTF-8','-','-'])
"""
    with tempfile.TemporaryDirectory() as work, tempfile.TemporaryFile() as out:
        subprocess.run(
            [sys.executable, "-I", "-S", "-c", wrapper, binary],
            input=pdf,
            stdout=out,
            stderr=subprocess.DEVNULL,
            check=True,
            timeout=25,
            cwd=work,
            env={"HOME": work},
        )
        out.seek(0)
        raw = out.read(400001)
        if len(raw) > 400000:
            raise ValueError("Full text exceeds 400000 bytes")
        return raw.decode().strip()


# Terms are public, independent of submissions, and used only before a campaign.
QUERIES = {
    "Polynomial time for 3-SAT": 'all:"3-SAT" AND all:"polynomial time"',
    "A circuit lower bound for half-clique": 'all:clique AND all:"circuit lower bounds"',
    "The log-rank conjecture": 'all:"log-rank conjecture"',
    "The Caccetta–Häggkvist conjecture for directed triangles": "all:Caccetta AND all:triangle",
    "The Turán density of the tetrahedron": "all:tetrahedron AND all:hypergraph",
    "Tightness of the theta bound for the seven-cycle": 'all:"Shannon capacity" AND all:cycles',
    "The Fourier entropy–influence conjecture": 'all:"Fourier entropy" AND all:influence',
    "Tuza’s triangle packing and covering conjecture": "all:Tuza AND all:triangle",
    "Simultaneous separation in the lonely runner conjecture": 'all:"lonely runner"',
}


def collect(title, ids, cutoff, client):
    found = {}
    queries = []
    if ids:
        queries.append(
            (INDEX, "/api/query?" + urlencode({"id_list": ",".join(ids), "max_results": len(ids)}))
        )
    queries.append(
        (
            INDEX,
            "/api/query?"
            + urlencode(
                {
                    "search_query": QUERIES.get(title, "all:" + title),
                    "max_results": 8,
                    "sortBy": "relevance",
                }
            ),
        )
    )
    queries.append(
        (
            REGISTRY,
            "/works?"
            + urlencode(
                {
                    "query.title": title,
                    "rows": 6,
                    "filter": "until-pub-date:" + cutoff.isoformat(),
                    "select": "title,DOI,published",
                }
            ),
        )
    )
    for host, path in queries:
        data = client.fetch(host, path)
        if not data:
            continue
        try:
            parser = arxiv_articles if host == INDEX else crossref_articles
            for paper in parser(data, cutoff):
                found[(paper["source"], paper["key"])] = paper
        except (KeyError, ValueError, ET.ParseError, TypeError, IndexError) as err:
            client.log[-1]["error"] = type(err).__name__
    papers = list(found.values())[:20]
    for p in [p for p in papers if p["source"] == "arxiv"][:5]:
        pdf = client.fetch(PAPERS, "/pdf/" + p["key"])
        if pdf:
            try:
                p["text"] = extract(pdf)
                p["pdf_sha256"] = sha(pdf)
            except (ValueError, subprocess.SubprocessError) as err:
                client.log[-1]["error"] = type(err).__name__
    return papers


def catalogue(root, index):
    """Local convenience listing. Reviewers receive no catalogue across topics."""
    lines = [
        f"评审文献快照  {index['suite']}  {index['as_of']}",
        "编号仅在同一题内有效。收录表示可检索，论文内容和数学结论未经逐篇复核。",
    ]
    for task, ref in index["tasks"].items():
        data = read(root / ref["file"])
        lines.extend(["", task, f"{ref['papers']} 条书目，{ref['full']} 篇有正文"])
        for i, p in enumerate(data["papers"], 1):
            status = "正文" if p["text"] else "书目"
            title = " ".join(p["title"].split())
            lines.append(f"L{i}  {status}  {p['source']} {p['key']}  {title}")
    atomic(root / "catalogue.txt", "\n".join(lines) + "\n")


def build(root, suite, tasks):
    """Resume complete topics from disk. Never replace a finished collection."""
    if not shutil.which("pdftotext"):
        raise RuntimeError("pdftotext is required for the literature preparation step")
    source, as_of = topics(suite, tasks)
    today = datetime.now(timezone.utc).date()
    cutoff = min(today, date.fromisoformat(as_of)) if as_of else today
    index = root / "index.json"
    if index.exists():
        raise ValueError("Library already frozen. Use a new destination to refresh it.")
    client = Gateway()
    refs = {}
    for task, (title, ids) in source.items():
        spec = {"task": task, "title": title, "ids": ids, "as_of": cutoff.isoformat()}
        if title in QUERIES:
            spec["search_query"] = QUERIES[title]
        path = root / (digest(spec) + ".json")
        if path.exists():
            saved = read(path)
            if saved["spec"] != spec:
                raise ValueError("Cached topic changed")
        else:
            client.log = []
            docs = collect(title, ids, cutoff, client)
            saved = {"spec": spec, "papers": docs, "requests": client.log}
            if not any(p["text"] for p in docs):
                atomic(path.with_suffix(".failed.json"), saved)
                raise ValueError(
                    "No readable papers for " + task + ". Check the request log and retry."
                )
            atomic(path, saved)
        refs[task] = {
            "file": path.name,
            "sha256": digest(saved),
            "papers": len(saved["papers"]),
            "full": sum(bool(p["text"]) for p in saved["papers"]),
        }
    result = {"suite": suite, "as_of": cutoff.isoformat(), "tasks": refs}
    catalogue(root, result)
    atomic(index, result)
    return result
