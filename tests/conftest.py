"""Entorno aislado para todas las pruebas: datos, catálogo y config en una carpeta temporal.
Se fija ANTES de importar el sistema (las rutas de datos se leen al importar sistema.comun)."""
import json, os, shutil, sys, tempfile
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
BASE = os.environ.setdefault("FABRICA_TEST_BASE", tempfile.mkdtemp(prefix="fabrica-tests-"))  # una sola vez aunque se importe 2 veces
DATOS = os.path.join(BASE, "datos")
os.environ.update({"SISTEMA_DATOS": DATOS, "SISTEMA_CATALOGO": os.path.join(BASE, "catalogo.json"),
                   "SISTEMA_COMBOS": os.path.join(BASE, "combos.json"), "SISTEMA_CONFIG": os.path.join(BASE, "config.json")})
for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN", "YT_API_KEY"):
    os.environ.pop(k, None)


def formato(nombre, **extra):
    return {"estado": "activo", "html": f"x/{nombre}.html", "duracion": 40.0, "inicio": "#go", "tono_ok": True,
            "controles": {"mus": [False]}, "hook_zona": [0.05, 0.25],
            "hooks": [f"Can 1 ball reach *{n}*?" for n in (64, 128, 256, 512)],
            "titulos": [f"{nombre} title {i}" for i in range(4)], "mecanica": f"The {nombre} machine doubles every ball.",
            "serie": nombre.title(), "tags": [nombre], **extra}


CATALOGO = {"prensa": formato("prensa"), "sierra": formato("sierra"), "capas": formato("capas"),
            "apagado": formato("apagado", estado="pendiente")}


@pytest.fixture(autouse=True)
def entorno():
    """Cada prueba arranca con datos vacíos, catálogo de 3 formatos activos y la config real."""
    shutil.rmtree(DATOS, ignore_errors=True)
    os.makedirs(DATOS)
    json.dump(CATALOGO, open(os.environ["SISTEMA_CATALOGO"], "w"))
    json.dump([], open(os.environ["SISTEMA_COMBOS"], "w"))
    shutil.copy(os.path.join(ROOT, "sistema", "config.json"), os.environ["SISTEMA_CONFIG"])
    yield DATOS


def poner_catalogo(cat):
    json.dump(cat, open(os.environ["SISTEMA_CATALOGO"], "w"))
