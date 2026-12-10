"""ALTA de un formato: lo graba completo con el grabador, pasa el QC y prepara el PR que lo activa.

    python -m sistema.alta prensa_x3            # graba out/alta/prensa_x3.mp4 + 6 cuadros + PR.md
    python -m sistema.alta prensa_x3 --activar  # (workflow) además pone estado "activo" en el catálogo del PR

Mergear el PR = el formato entra en la rotación diaria. Cerrar = queda pendiente."""
import argparse, json, os, sys
from sistema.comun import D, P, catalogo, guardar, leer
from render.record import grabar


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("formato")
    ap.add_argument("--activar", action="store_true")
    ap.add_argument("--dur", type=float)
    a = ap.parse_args()
    cat = catalogo()
    if a.formato not in cat:
        sys.exit(f"'{a.formato}' no está en sistema/catalogo.json. Formatos: {', '.join(cat)}")
    fmt = cat[a.formato]
    from sistema.ficha import faltantes_ficha
    falta = faltantes_ficha(fmt)                    # D1: sin captura + timeline + gancho + contador no se programa
    if falta:
        sys.exit(f"'{a.formato}' no tiene ficha viral completa (sección D1): falta {', '.join(falta)}")
    out = D("alta", a.formato + ".mp4")
    inf = grabar({"formato": a.formato, "seed": 1, "tono": 0, "controles": {}}, out, dur=a.dur)
    fallas = [k for k, v in (inf.get("qc") or {}).items() if not v] or ([] if inf.get("ok") else [inf.get("error")])
    L = [f"## Alta del formato `{a.formato}`", "", f"- Página: `{fmt['html']}` · duración {fmt['duracion']} s",
         f"- Título de ejemplo: {fmt['titulos'][0]}", f"- Descripción: {fmt['mecanica']}",
         f"- Audio: {inf.get('lufs')} LUFS, pico {inf.get('true_peak_dbfs')} dBTP · grabado en {inf.get('seg_total')} s",
         f"- Control de calidad: {'✅ pasa' if not fallas else '❌ ' + ', '.join(map(str, fallas))}", "",
         f"![lado a lado]({os.environ.get('URL_IMAGENES', '')}{os.path.relpath(inf['lado_a_lado'], D())})" if inf.get("lado_a_lado") else "",
         *[f"- ⚠️ {n}" for n in inf.get("notas_virales", [])], "",
         f"![6 cuadros]({os.environ.get('URL_IMAGENES', '')}{os.path.relpath(inf['cuadros_control'], D())})" if inf.get("cuadros_control") else "", "",
         "**Mergear = activar** (entra en la rotación diaria). Revisá que el final no se corte: si la duración está mal,",
         "corregí `duracion` en sistema/catalogo.json dentro de este PR antes de mergear."]
    with open(D("alta", a.formato + "_PR.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    if a.activar and not fallas:
        c = leer(P("sistema", "catalogo.json"))
        c[a.formato]["estado"] = "activo"
        guardar(P("sistema", "catalogo.json"), c)
    print("\n".join(L))
    sys.exit(0 if not fallas else 1)


if __name__ == "__main__":
    main()
