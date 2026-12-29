"""Read the public Google Scholar profile and save the numbers in _data/scholar.json.
Runs once a day from .github/workflows/scholar.yml. If Scholar does not answer,
nothing is changed and the website keeps showing the last numbers."""
import datetime, html, json, pathlib, re, sys, urllib.request

USER = "Zaf5EhQAAAAJ"
OUT = pathlib.Path(__file__).resolve().parent.parent / "_data" / "scholar.json"


def stop(reason):
    print(f"::warning::Google Scholar numbers not updated: {reason}")
    sys.exit(0)


try:
    req = urllib.request.Request(
        f"https://scholar.google.com/citations?user={USER}&hl=en",
        headers={"User-Agent": "Mozilla/5.0 (compatible; citation-updater)"})
    page = html.unescape(urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace"))
except Exception as e:
    stop(e)

# table order: citations (all, recent), h-index (all, recent), i10-index (all, recent)
table = [int(n) for n in re.findall(r'gsc_rsb_std">(\d+)<', page)]
labels = [int(y) for y in re.findall(r'class="gsc_g_t"[^>]*>(\d{4})<', page)]
# a year with no citations has no bar; z-index counts the years back from the newest (1 = newest)
bars = {int(z): int(n) for z, n in re.findall(r'class="gsc_g_a"[^>]*z-index:(\d+)[^>]*><span class="gsc_g_al">(\d+)<', page)}
if len(table) != 6 or not labels or not bars:
    stop("the page did not contain the numbers")

newest = max(labels)
new = {
    "updated": datetime.datetime.now(datetime.timezone.utc).date().isoformat(),
    "citations": table[0], "h_index": table[2], "i10_index": table[4],
    "years": [{"year": y, "citations": bars.get(newest - y + 1, 0)} for y in sorted(labels)],
}
if OUT.exists() and new["citations"] < json.loads(OUT.read_text())["citations"] * 0.8:
    stop("the new total is far below the old one, so it looks wrong")
OUT.write_text(json.dumps(new, indent=2) + "\n")
print(json.dumps(new))
