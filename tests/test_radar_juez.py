import datetime as dt
from research.radar import analizar, mecanicas
from architect.propose import hook_valido, juzgar


def test_mecanicas_por_titulo():
    assert "prensa" in mecanicas("The hydraulic press crushes 1 ball")
    assert "merge" in mecanicas("Merge to the FINAL form")


def test_outlier_y_pieza_que_falta():
    hoy = dt.datetime.now(dt.timezone.utc)
    vids = [{"id": f"v{i}", "titulo": "ball run", "canal_id": "c", "canal": "C", "publicado": (hoy - dt.timedelta(days=5)).isoformat(),
             "vistas": 1000} for i in range(4)]
    vids.append({"id": "top", "titulo": "Merge to the final form", "canal_id": "c", "canal": "C",
                 "publicado": (hoy - dt.timedelta(days=2)).isoformat(), "vistas": 50000})
    top = analizar(vids, {"c": {"subs": 10, "creado": (hoy - dt.timedelta(days=30)).isoformat()}})
    assert top[0]["id"] == "top" and top[0]["outlier"] == 50.0 and top[0]["velocidad"] == 25000
    assert top[0]["falta"] == ["merge"]


def test_hooks_segun_reglas():
    z = [0.05, 0.25]
    assert hook_valido("Can 1 ball break *2048* layers?", z)
    assert not hook_valido("Wow", z)                                     # pocas palabras
    assert not hook_valido("*a* *b* *c* d e f", z)                       # demasiadas resaltadas
    assert not hook_valido("no highlighted words in this one", z)


def test_juez_acepta_bueno_y_rechaza_cada_falla():
    bueno = {"ok": True, "qc": {"x": True}, "seg": 40, "eventos": [{"tipo": "premio", "t": 0.3}, {"tipo": "climax", "t": 33}]}
    assert juzgar({}, bueno) == []
    assert juzgar({}, {**bueno, "seg": 90})
    assert juzgar({}, {**bueno, "eventos": [{"tipo": "premio", "t": 14}]})
    assert juzgar({}, {**bueno, "eventos": [{"tipo": "climax", "t": 10}]})
    assert juzgar({}, {**bueno, "ok": False, "qc": {"no_negro": False}}) == ["no_negro"]
