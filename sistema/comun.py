"""Rutas, lectura/escritura de JSON y utilidades que usan todas las partes del sistema."""
import datetime as dt, json, os, subprocess
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
# Datos que el sistema escribe solo. SISTEMA_DATOS los manda a otra carpeta (simulacros y pruebas: no ensucian el repo).
DATOS = os.environ.get("SISTEMA_DATOS", ROOT)
D = lambda *a: os.path.join(DATOS, *a)
HISTORIAL = D("history.json")
PESOS = D("growth", "weights.json")
METRICAS = D("growth", "metricas.json")
COMBINACIONES = D("growth", "combinaciones.json")     # lista negra (< 50 vistas a las 6 h) y ganadoras (> 1K)
ESTADO = D("sistema", "ESTADO.md")
COMBOS = os.environ.get("SISTEMA_COMBOS", P("sistema", "combos.json"))
# Catálogo y config también se pueden apuntar a otro archivo (pruebas): se leen en cada llamada.
_catalogo = lambda: os.environ.get("SISTEMA_CATALOGO", P("sistema", "catalogo.json"))
_config = lambda: os.environ.get("SISTEMA_CONFIG", P("sistema", "config.json"))


def leer(path, defecto=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return defecto


def guardar(path, data):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
    os.replace(tmp, path)


def config():
    return leer(_config())


def catalogo(solo_activos=False):
    c = {k: v for k, v in leer(_catalogo()).items() if not k.startswith("_")}
    return {k: v for k, v in c.items() if v.get("estado") == "activo"} if solo_activos else c


def combos(solo_aprobados=True):
    """solo_aprobados=True → los que están en rotación: "aprobado" y "prueba" (a prueba con cupo diario)."""
    c = leer(COMBOS, [])
    return [x for x in c if x.get("estado") in ("aprobado", "prueba")] if solo_aprobados else c


def historial():
    return leer(HISTORIAL, [])


def hoy_local(cfg=None):
    tz = ZoneInfo((cfg or config())["zona_horaria"])
    return dt.datetime.now(tz)


def sh(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def anotar_estado(seccion, lineas):
    """Reemplaza una sección de sistema/ESTADO.md (lo que el usuario lee desde el celular)."""
    txt = open(ESTADO, encoding="utf-8").read() if os.path.exists(ESTADO) else "# Estado del sistema\n"
    ini, fin = f"<!-- {seccion} -->", f"<!-- /{seccion} -->"
    bloque = f"{ini}\n## {seccion}\n" + "\n".join(lineas) + f"\n{fin}"
    if ini in txt:
        a, b = txt.index(ini), txt.index(fin) + len(fin)
        txt = txt[:a] + bloque + txt[b:]
    else:
        txt = txt.rstrip() + "\n\n" + bloque + "\n"
    os.makedirs(os.path.dirname(ESTADO), exist_ok=True)
    with open(ESTADO, "w", encoding="utf-8") as f:
        f.write(txt)
