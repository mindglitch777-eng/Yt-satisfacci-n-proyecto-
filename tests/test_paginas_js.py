"""Cada página del catálogo tiene que tener JavaScript válido (un comentario mal puesto dejó banderas en negro, 14/12)."""
import json, re, shutil, subprocess
from pathlib import Path
import pytest

RAIZ = Path(__file__).resolve().parents[1]

def _paginas():
    c = json.loads((RAIZ / "sistema/catalogo.json").read_text())
    fs = c.get("formatos", c)
    for k, f in (fs.items() if isinstance(fs, dict) else enumerate(fs)):
        if isinstance(f, dict) and str(f.get("html", "")).endswith(".html"):
            yield k, RAIZ / f["html"]

@pytest.mark.skipif(not shutil.which("node"), reason="sin node")
@pytest.mark.parametrize("nombre,html", list(_paginas()))
def test_js_parsea(nombre, html):
    if not html.exists():
        pytest.skip("sin html")
    js = "\n;\n".join(re.findall(r"<script>([\s\S]*?)</script>", html.read_text()))
    r = subprocess.run(["node", "-e", "new Function(require('fs').readFileSync(0,'utf8'))"], input=js, text=True, capture_output=True)
    assert r.returncode == 0, f"{nombre}: {r.stderr.strip().splitlines()[-1:]}"
