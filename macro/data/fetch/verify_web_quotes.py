"""Check quotations from modern publications and online editions against the documents themselves.

    python3 data/fetch/verify_web_quotes.py                      # every quotation snapshot with "sources"
    python3 data/fetch/verify_web_quotes.py data/snapshots/x.csv  # selected snapshots
    python3 data/fetch/verify_web_quotes.py --offline            # use the cache only

data/fetch/verify_quotes.py checks quotations from the classical-Chinese corpus. This script does the
same for the other rows of a quotation snapshot (columns id, value, numeral, file, quote): a row whose
`file` is a key of the "sources" object in the snapshot's .json is looked up in that document.

    "sources": {
      "bbm2017": {"url": "https://.../paper.pdf", "format": "pdf", "sha256": "...",
                  "version": "accepted manuscript", "retrieved": "2026-10-13"},
      ...
    }

`format` is pdf (text extracted with pdftotext), html (tags removed), json (all string values),
txt, or image (a scanned page read by eye: such rows are counted but not checked here, and the
source entry says which page was read). An entry may add "user_agent" for a host that refuses the default
one, and "charmap" for a PDF whose fonts put characters in Unicode's private use area: an object that maps each
such character to the one printed, applied to the extracted text before it is normalized. A web page that is not
in UTF-8 names its "encoding" (China's Ministry of Finance's mobile site serves GB2312, read as gb18030, its
superset). A PDF set in two columns names its "columns", [page width, page height] in points: each half of every
page is also read on its own (the People's Bank of China's Financial Stability Report). Each document is downloaded once into $WEB_CACHE (default ~/.cache/finance-study/web) and its SHA-256 is compared with the one recorded
when the chapter was written; a different hash is reported (the site may have changed the file)
but the quotations are still searched. Text and quotation are compared after normalizing
whitespace (a space next to a Chinese character is dropped), line-end hyphenation, typographic quotes
and dashes, and Unicode compatibility forms.
A site that cannot be reached is reported, not counted as a failure: network access differs
between sessions (docs/WORKFLOW.md §0). So is a "pdf" source whose download is not a PDF (a site may
answer a script with a bot-check or error page): it is not cached, and a cached file that is not a PDF
is reported with its path, so that it can be deleted and fetched again by hand.
"""
from __future__ import annotations

import csv
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import unicodedata
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
SNAPSHOTS = HERE.parent / "snapshots"
CACHE = Path(os.environ.get("WEB_CACHE", Path.home() / ".cache" / "finance-study" / "web"))
UA = "Mozilla/5.0 (X11; Linux x86_64) finance-study quotation check"
# A space next to a Chinese character is dropped: pdftotext turns the line ends of a Chinese text into spaces,
# and Chinese writing has none of its own (applied to text and quotation alike, so no match is lost).
CJK_GAP = re.compile(r"(?<=[\u3000-\u303f\u3400-\u9fff]) | (?=[\u3000-\u303f\u3400-\u9fff])")


LIGATURES = {"ff", "fi", "fl", "ffi", "ffl"}


def remap(text: str, src: dict) -> str:
    """The text with the source's "charmap" applied: characters the PDF's fonts put in the private use area, or an
    ordinary character a font draws in place of a ligature (the fonts of Gertler and Kiyotaki 2010 put fi at U+2026)."""
    m = src.get("charmap")
    if not m:
        return text
    assert all(len(k) == 1 and (0xE000 <= ord(k) <= 0xF8FF or v in LIGATURES) for k, v in m.items()), \
        "charmap maps private-use characters, or a character a font draws for a ligature, only"
    return text.translate(str.maketrans(m))


def normalize(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    s = re.sub(r"([a-z])-[ \t]*\n\s*([a-z])", r"\1\2", s)   # a word hyphenated at a line end
    s = re.sub(r"(\d)-[ \t]*\n\s*(\d)", r"\1-\2", s)        # a range such as 5-12 broken after the dash
    # soft hyphen, the direction marks, and the zero-width space the AER's PDFs put around mathematics: removed
    for a, b in [("‘", "'"), ("’", "'"), ("“", '"'), ("”", '"'), ("–", "-"), ("—", "-"),
                 ("­", ""), ("‎", ""), ("‏", ""), ("\u200b", "")]:
        s = s.replace(a, b)
    s = re.sub(r"\s+", " ", s).strip()
    return CJK_GAP.sub("", s)                                # a line break inside Chinese text


def strings_in(obj) -> list[str]:
    if isinstance(obj, str):
        return [obj]
    if isinstance(obj, dict):
        return [s for v in obj.values() for s in strings_in(v)]
    if isinstance(obj, list):
        return [s for v in obj for s in strings_in(v)]
    return []


def column_opts(columns: list[int] | None) -> list[list[str]]:
    """pdftotext options: the whole page, the page as laid out, and, for a source whose pages are set in two columns
    ("columns": [page width, page height] in points), each half of the page on its own (pdftotext reads the two
    columns of a Chinese page line by line across the gutter otherwise)."""
    opts: list[list[str]] = [[], ["-layout"]]
    if columns:
        w, h = columns
        opts += [["-x", "0", "-y", "0", "-W", str(w // 2), "-H", str(h)],
                 ["-x", str(w // 2), "-y", "0", "-W", str(w - w // 2), "-H", str(h)]]
    return opts


def text_of(path: Path, fmt: str, encoding: str = "utf-8", columns: list[int] | None = None) -> str:
    if fmt == "pdf":
        # pdftotext's reading order joins words hyphenated at line ends (and also ranges such as
        # "5-" + "12%"); -layout keeps the lines as printed. Search both.
        runs = [subprocess.run(["pdftotext", "-enc", "UTF-8", *opt, str(path), "-"], capture_output=True, text=True,
                               check=True).stdout for opt in column_opts(columns)]
        return "\n\f\n".join(runs)
    raw = path.read_text(encoding=encoding, errors="replace")
    if fmt == "html":
        raw = re.sub(r"<(script|style)\b.*?</\1>", " ", raw, flags=re.S | re.I)
        return html.unescape(re.sub(r"<[^>]+>", " ", raw))
    if fmt == "json":
        return html.unescape(re.sub(r"<[^>]+>", " ", "\n".join(strings_in(json.loads(raw)))))
    return raw


def is_pdf(data: bytes) -> bool:
    return b"%PDF-" in data[:1024]


def fetch(key: str, src: dict, offline: bool) -> tuple[Path | None, str]:
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{key}.{src['format']}"
    if not path.exists():
        if offline:
            return None, "not in the cache (--offline)"
        try:
            # a few hosts refuse browser-like agents (FRASER accepts curl's): a source may name its own
            req = urllib.request.Request(src["url"], headers={"User-Agent": src.get("user_agent", UA)})
            with urllib.request.urlopen(req, timeout=90) as r:
                body, ctype = r.read(), r.headers.get("Content-Type", "?")
        except Exception as e:  # noqa: BLE001 - any network failure is reported, not fatal
            return None, f"cannot download ({e.__class__.__name__}: {e})"
        if src["format"] == "pdf" and not is_pdf(body):
            return None, f"the download is not a PDF ({ctype}; a bot-check or error page?): not cached"
        path.write_bytes(body)
    if src["format"] == "pdf" and not is_pdf(path.read_bytes()):
        return None, f"the cached file is not a PDF (a bot-check or error page?): delete {path} and fetch it again"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if src.get("sha256") and digest != src["sha256"]:
        return path, f"SHA-256 differs from the recorded one ({digest[:12]}… vs {src['sha256'][:12]}…)"
    return path, ""


def snapshots_with_sources() -> list[Path]:
    out = []
    for f in sorted(SNAPSHOTS.glob("*.json")):
        meta = json.loads(f.read_text(encoding="utf-8"))
        if meta.get("sources") and f.with_suffix(".csv").exists():
            out.append(f.with_suffix(".csv"))
    return out


def main(paths: list[Path], offline: bool) -> None:
    bad, notes, found, skipped = [], [], 0, 0
    for snap in paths:
        meta = json.loads(snap.with_suffix(".json").read_text(encoding="utf-8"))
        sources = meta.get("sources", {})
        texts: dict[str, str | None] = {}
        with snap.open(encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                key = row["file"]
                if key not in sources:
                    continue
                src = sources[key]
                if src["format"] == "image" or not row["quote"].strip():
                    skipped += 1
                    continue
                if key not in texts:
                    path, msg = fetch(key, src, offline)
                    if msg:
                        notes.append(f"{snap.name}:{key}: {msg}")
                    texts[key] = (normalize(remap(text_of(path, src["format"], src.get("encoding", "utf-8"),
                                                          src.get("columns")), src))
                                  if path else None)
                if texts[key] is None:
                    skipped += 1
                    continue
                if normalize(row["quote"]) in texts[key]:
                    found += 1
                else:
                    bad.append(f"{snap.name}:{row['id']}: quotation not found in {key} ({src['url']})")
    for n in notes:
        print("NOTE:", n)
    for b in bad:
        print("ERROR:", b)
    print(f"{found} quotations found verbatim; {skipped} rows not checked here (scanned pages, rows without a "
          f"quotation, or documents that could not be downloaded).")
    if bad:
        raise SystemExit(1)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--offline"]
    main([Path(a) for a in args] or snapshots_with_sources(), "--offline" in sys.argv)
