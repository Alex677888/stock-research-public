"""Build one self-contained first page plus a machine-readable public snapshot."""
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def build(source, output):
    snapshot = source / "data/snapshot.json"
    data = json.dumps(json.loads(snapshot.read_text()), ensure_ascii=False, separators=(",", ":"))
    # Escape HTML delimiters even when an upstream headline includes a closing script tag.
    data = data.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    markup = (source / "index.html").read_text()
    markup = markup.replace('<link rel="stylesheet" href="./site.css">',
                            "<style>" + (source / "site.css").read_text() + "</style>")
    markup = markup.replace('<script src="./site.js"></script>',
                            '<script type="application/json" id="research-data">' + data +
                            "</script><script>" + (source / "site.js").read_text() + "</script>")
    (output / "data").mkdir(parents=True, exist_ok=True)
    (output / "index.html").write_text(markup)
    shutil.copyfile(snapshot, output / "data/snapshot.json")

if __name__ == "__main__":
    build(ROOT / "dist", ROOT / "pages-output")
