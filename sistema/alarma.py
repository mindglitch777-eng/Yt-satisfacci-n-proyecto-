"""ALARMA (fase 0, 29/12/2026): si YouTube deja de mostrar el canal, la fábrica se pausa sola y avisa.

Regla: si los últimos `seguidos` videos publicados después de `config.alarma.desde` que ya tienen su lectura de las 6 h
tienen menos de `vistas_6h_min` vistas cada uno, se deshabilita el workflow fabrica.yml (API de GitHub) y se abre un
issue en el repo (GitHub le manda un mail al dueño). Nunca borra ni cambia videos.
Para volver a prenderla: habilitar fabrica.yml en Actions y poner `alarma.desde` en la fecha de la vuelta.

    python -m sistema.alarma            # evalúa y actúa (necesita GITHUB_TOKEN y GITHUB_REPOSITORY)
    python -m sistema.alarma --seco     # solo dice qué haría
"""
import argparse, datetime as dt, json, os, sys, urllib.request
from sistema.comun import METRICAS, config, historial, leer


def evaluar(hist, metr, cfg):
    al = cfg.get("alarma") or {}
    minimo, n, desde = al.get("vistas_6h_min", 50), al.get("seguidos", 2), al.get("desde")
    d0 = dt.datetime.fromisoformat(desde) if desde else None
    lecturas = []
    for h in hist:
        p, vid = h.get("publicar_en"), h.get("video_id")
        if not p or not vid:
            continue
        t = dt.datetime.fromisoformat(p)
        if d0 and t < d0:
            continue
        lec = (metr.get(vid) or {}).get("6")
        if lec and lec.get("views") is not None:
            lecturas.append((t, vid, lec["views"]))
    lecturas.sort()
    ult = lecturas[-n:]
    disparar = len(ult) == n and all(v < minimo for _, _, v in ult)
    return disparar, ult


def gh(metodo, ruta, datos=None):
    req = urllib.request.Request(f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}{ruta}", method=metodo,
                                 data=json.dumps(datos).encode() if datos is not None else None,
                                 headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
                                          "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        txt = r.read()
        return json.loads(txt) if txt else {}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--seco", action="store_true"); a = ap.parse_args()
    disparar, ult = evaluar(historial(), leer(METRICAS, {}), config())
    print("alarma:", "DISPARA" if disparar else "ok", [(v, n) for _, v, n in ult])
    if not disparar or a.seco:
        return
    wf = gh("GET", "/actions/workflows/fabrica.yml")
    if wf.get("state") != "active":
        print("la fábrica ya estaba pausada"); return
    gh("PUT", "/actions/workflows/fabrica.yml/disable")
    abiertos = gh("GET", "/issues?state=open&labels=alarma")
    if not abiertos:
        cuerpo = ("La fábrica se pausó sola: los últimos videos tuvieron menos de "
                  f"{config()['alarma']['vistas_6h_min']} vistas a las 6 h.\n\n"
                  + "\n".join(f"- https://youtube.com/shorts/{v}: {n} vistas" for _, v, n in ult)
                  + "\n\nNo se borró ni cambió ningún video. Para volver a prenderla: habilitar 'Fábrica' en Actions "
                    "y poner alarma.desde en sistema/config.json en la fecha de la vuelta.")
        gh("POST", "/issues", {"title": "Alarma: la fábrica se pausó sola", "body": cuerpo, "labels": ["alarma"]})
    print("fábrica pausada y aviso abierto")


if __name__ == "__main__":
    main()
