import datetime as dt, random
from growth.learn import puntaje, recalcular_pesos, reporte
from sistema.comun import config


def historia(n=40, ganador=90, seed=1):
    """Videos sintéticos: el tono `ganador` rinde 3x más vistas. El aprendizaje tiene que encontrarlo."""
    r, hist, metr = random.Random(seed), [], {}
    for i in range(n):
        tono = r.choice([0, 90, 200])
        g = {"formato": r.choice("abc"), "combo": "base", "tono": tono, "hook": r.randint(0, 3), "acento": 0,
             "controles": {"mus": False}, "titulo": 0, "seed": i}
        hist.append({"video_id": f"v{i}", "genoma": g, "titulo": f"t{i}"})
        vistas = int(r.lognormvariate(8, 0.4) * (3 if tono == ganador else 1))
        metr[f"v{i}"] = {"168": {"views": vistas, "averageViewPercentage": 70, "subscribersGained": 0}}
    return hist, metr


def test_encuentra_la_pieza_ganadora():
    hist, metr = historia()
    pesos, eval_, med = recalcular_pesos(hist, metr, config())
    prob = {v: a / (a + b) for v, (a, b) in pesos["tono"].items()}
    assert max(prob, key=prob.get) == "90" and prob["90"] > 0.7


def test_pocos_videos_no_mueven_pesos():
    hist, metr = historia(n=3)
    assert recalcular_pesos(hist, metr, config())[0] == {}


def test_recalculo_idempotente():
    hist, metr = historia()
    assert recalcular_pesos(hist, metr, config())[0] == recalcular_pesos(hist, metr, config())[0]


def test_lectura_de_48h_vale_la_mitad():
    hist, metr = historia(n=8)
    for v in metr:
        metr[v] = {"48": metr[v]["168"]}
    pesos, _, _ = recalcular_pesos(hist, metr, config())
    assert sum(sum(ab) - 2 for ab in pesos["formato"].values()) == 8 * 0.5


def test_puntaje_premia_retencion_y_suscriptores():
    cfg = config()
    base = {"views": 1000, "averageViewPercentage": 50, "subscribersGained": 0}
    assert puntaje({**base, "averageViewPercentage": 90}, cfg) > puntaje(base, cfg)
    assert puntaje({**base, "subscribersGained": 10}, cfg) > puntaje(base, cfg)
    assert puntaje({"views": None}, cfg) == 0


def test_reporte_sin_datos_no_rompe():
    assert "Todavía no hay suficientes" in reporte({}, [], None, ["aviso"])
