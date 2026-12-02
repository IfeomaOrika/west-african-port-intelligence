from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "dashboard" / "index.template.html"
DATA = ROOT / "dashboard" / "data.json"
OUT_LOCAL = ROOT / "dashboard" / "index.html"
OUT_DOCS = ROOT / "docs" / "index.html"

def main():
    template = TEMPLATE.read_text()
    data = DATA.read_text()
    if "</script>" in data:
        raise SystemExit("data.json contains a script close tag; refusing to inject")
    html = template.replace("__DATA__", data)
    OUT_LOCAL.write_text(html)
    OUT_DOCS.parent.mkdir(parents=True, exist_ok=True)
    OUT_DOCS.write_text(html)
    print(f"built dashboard/index.html and docs/index.html ({len(html)} bytes each)")

if __name__ == "__main__":
    main()
