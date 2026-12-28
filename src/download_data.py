"""Re-download raw NHS England files listed in data/raw/*_manifest.json.

The manifests record every official file URL, download date (2026-12-23),
byte count and SHA-256 from the original acquisition. This script fetches
any missing file from its official england.nhs.uk URL and verifies size.
It does not scrape: URLs come from the saved manifests, which were built
from the official NHS England statistics pages (via their WordPress API,
because the HTML pages return a bot challenge to scripts).
"""
import hashlib, json, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def fetch(manifest: Path):
    data = json.loads(manifest.read_text())
    entries = data["files"] if isinstance(data, dict) and "files" in data else data
    for e in entries:
        dest = ROOT / e.get("local_path", e.get("path", ""))
        if dest.exists() and dest.stat().st_size == e.get("bytes"):
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        print("Downloading", e["file_url"])
        urllib.request.urlretrieve(e["file_url"], dest)
        digest = hashlib.sha256(dest.read_bytes()).hexdigest()
        assert digest == e["sha256"], f"SHA-256 mismatch for {dest}"
    print(manifest.name, "complete")
if __name__ == "__main__":
    for m in sorted((ROOT / "data/raw").glob("*_manifest.json")):
        fetch(m)
