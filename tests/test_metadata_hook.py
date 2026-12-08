import os
import pytest
from publish.metadata import hacer
from sistema.hook import dibujar, palabras_de

G = {"formato": "prensa", "combo": "base", "seed": 7, "titulo": 2}


def test_titulo_honesto_con_serie_y_parte():
    m = hacer(G, 12)
    assert m["title"].startswith("prensa title 2") and "#12" in m["title"] and len(m["title"]) <= 100
    assert "doubles every ball" in m["description"] and len(m["tags"]) <= 15 and len(set(m["tags"])) == len(m["tags"])


def test_metadatos_deterministas_por_semilla():
    assert hacer(G, 3) == hacer(G, 3)


def test_hook_entra_y_resalta(tmp_path):
    r = dibujar("Can 1 ball break *2048* layers?", [0.05, 0.25], str(tmp_path / "h.png"))
    assert r["lineas"] in (1, 2) and os.path.getsize(tmp_path / "h.png") > 1000


def test_hook_que_no_entra_falla(tmp_path):
    with pytest.raises(ValueError):
        dibujar(" ".join(["supercalifragilistic"] * 30), [0.05, 0.08], str(tmp_path / "h.png"))


def test_hook_resaltado_con_signo_pegado_no_deja_asteriscos():
    assert palabras_de("How deep can 1 ball *drill*?")[-1] == ("drill?", True)
    assert all("*" not in w for w, _ in palabras_de("*Who* wins, *red*!"))
