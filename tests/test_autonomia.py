"""Autonomía sin humano: vara de satisfacción, variantes honestas, juez, cupo de pruebas y decisión aprobar/retirar."""
import json, os, random, subprocess
import pytest
from conftest import CATALOGO, ROOT, formato, poner_catalogo
from sistema import vara
from sistema.comun import COMBOS, combos, config, guardar, leer
from sistema.genoma import elegir
from architect.propose import juzgar, variantes
from growth.learn import decidir_pruebas

REF = leer(os.path.join(ROOT, "sistema", "vara_ref.json"))


def test_vara_calibrada_aprueba_lo_que_ya_funciona():
    """Cada viral de referencia y cada video del canal supera el piso diario; el umbral para nuevos es exigente."""
    piso = config()["qc"]["vara_piso"]
    assert REF and len(REF["puntajes_ref"]) >= 20
    assert min(REF["puntajes_ref"].values()) >= piso
    assert 0.75 <= REF["umbral"] <= 0.95


@pytest.mark.parametrize("nombre,v,a,vara_max", [
    ("quieto", "color=c=black", "anullsrc=r=44100", "piso"),   # roto: nada se mueve ni suena → ni siquiera se sube
    ("tono_fijo", "testsrc2", "sine=f=440", "umbral"),          # ruido sin golpes ni escalada → no entra como formato nuevo
])
def test_vara_rechaza_videos_aburridos(tmp_path, nombre, v, a, vara_max):
    out = str(tmp_path / f"{nombre}.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"{v}{':' if '=' in v else '='}s=270x480:r=30",
                    "-f", "lavfi", "-i", a, "-t", "20", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", out], check=True)
    r = vara.puntuar(out)
    tope = config()["qc"]["vara_piso"] if vara_max == "piso" else REF["umbral"]
    assert r["puntaje"] < tope, r


def test_vara_puntua_fallas_con_nombre():
    m = dict(REF["medidas"][next(iter(REF["medidas"]))], hueco_max_s=30, escalada=-0.8)
    r = vara.puntuar_medidas(m, REF)
    assert any(f.startswith("hueco_max_s") for f in r["fallas"]) and any(f.startswith("escalada") for f in r["fallas"])


def test_variantes_dicen_la_verdad_y_no_repiten_la_de_fabrica():
    fmt = {"genes_pagina": {"split": [3, 2, 4], "cap": [900, 1300], "t1": "splits into {split}"}}
    vs = variantes(fmt)
    assert len(vs) == 5 and {"split": 3, "cap": 900, "t1": "splits into 3"} not in vs
    assert all(v["t1"] == f"splits into {v['split']}" for v in vs)


def test_catalogo_real_titulos_de_variante_coinciden_con_la_perilla():
    cat = json.load(open(os.path.join(ROOT, "sistema", "catalogo.json")))
    for f, fmt in cat.items():
        if f.startswith("_"):
            continue
        for ctl in variantes(fmt):
            for t in fmt.get("titulos_variante", []):
                assert "{" not in t.format(**ctl)
            if "split" in ctl and "t1" in ctl:            # formatos viejos: gancho dibujado por la página
                assert str(ctl["split"]) in ctl["t1"]
        for g in (fmt.get("viral") or {}).get("ganchos", []):  # formatos virales: el HUD completa {split}/{meta}
            assert len(g) == 2


def test_juez_rechaza_lo_poco_satisfactorio():
    inf = {"ok": True, "qc": {"x": True}, "seg": 40, "eventos": [],
           "vara": {"puntaje": 0.7, "umbral": 0.9, "fallas": ["escalada=-0.2 (viral: 0.32–0.99)"]}}
    assert any("poco satisfactorio" in f for f in juzgar({}, inf))
    inf["vara"]["puntaje"] = 0.95
    assert juzgar({}, inf) == []


def test_cupo_de_pruebas_por_dia():
    guardar(COMBOS, [{"id": f"prensa-v{i}", "formato": "prensa", "estado": "prueba",
                      "controles_fijos": {"cap": [1000 + i]}} for i in range(6)])
    rng, hoy = random.Random(3), []
    for _ in range(5):
        g, _ = elegir([], hoy, rng)
        hoy.append(g)
    assert sum(1 for g in hoy if g.get("prueba")) <= config()["pruebas_por_dia"]


def test_retirados_no_entran_en_rotacion():
    guardar(COMBOS, [{"id": "a", "formato": "prensa", "estado": "retirado"},
                     {"id": "b", "formato": "prensa", "estado": "prueba"}])
    assert [c["id"] for c in combos()] == ["b"]


def _ev(combo, p, n):
    return [({"genoma": {"formato": "prensa", "combo": combo}}, p, 1.0, {}) for _ in range(n)]


@pytest.mark.parametrize("p_var,n,esperado", [
    (1.0, 3, "aprobado"),     # rinde como la base
    (0.5, 3, "retirado"),     # rinde la mitad
    (0.8, 3, "prueba"),       # dudoso: sigue juntando datos
    (0.8, 6, "aprobado"),     # dudoso pero con datos suficientes y ≥ 0.8
    (0.75, 6, "retirado"),    # dudoso y no levanta
    (2.0, 2, "prueba"),       # pocos videos: no decide todavía
])
def test_aprendizaje_decide_las_pruebas_solo(p_var, n, esperado):
    cs = [{"id": "v1", "formato": "prensa", "estado": "prueba"}]
    ev = _ev("base", 1.0, 5) + _ev("v1", p_var, n)
    cs, notas = decidir_pruebas(cs, ev, config())
    assert cs[0]["estado"] == esperado
    assert bool(notas) == (esperado != "prueba")
