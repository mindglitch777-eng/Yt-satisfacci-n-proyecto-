"""Fase 0 (29/12/2026): títulos que no se repiten y alarma que pausa la fábrica."""
from publish.metadata import hacer
from sistema.alarma import evaluar
from sistema.comun import catalogo


def _g(f):
    return {"formato": f, "seed": 7, "titulo": 0, "pagina": {}}


def test_titulo_usado_no_se_repite():
    f = next(k for k, v in catalogo(solo_activos=True).items() if len(v["titulos"]) >= 2)
    primero = hacer(_g(f), 1)["title"].split(" | ")[0]
    segundo = hacer(_g(f), 2, usados=[primero])["title"].split(" | ")[0]
    assert segundo != primero


def test_alarma_dispara_con_dos_videos_sin_vistas():
    cfg = {"alarma": {"vistas_6h_min": 50, "seguidos": 2, "desde": "2026-12-29T00:00:00+00:00"}}
    hist = [{"publicar_en": "2026-12-30T21:07:00+00:00", "video_id": "a"},
            {"publicar_en": "2026-12-31T21:07:00+00:00", "video_id": "b"},
            {"publicar_en": "2026-12-20T21:07:00+00:00", "video_id": "viejo"}]
    assert evaluar(hist, {"a": {"6": {"views": 3}}, "b": {"6": {"views": 1}}}, cfg)[0]
    assert not evaluar(hist, {"a": {"6": {"views": 3}}, "b": {"6": {"views": 900}}}, cfg)[0]
    assert not evaluar(hist, {"a": {"6": {"views": 3}}, "viejo": {"6": {"views": 0}}}, cfg)[0]   # antes de "desde" no cuenta
