"""Clasificación de errores de YouTube (lo que decide si el Gerente reintenta hoy, mañana o avisa)."""
import datetime as dt
import pytest
from googleapiclient.errors import HttpError
from publish import upload as UP


class Resp(dict):
    def __init__(self, status):
        super().__init__(status=str(status))
        self.status, self.reason = status, "x"


def falla_con(monkeypatch, status, contenido):
    class Ins:
        def execute(self):
            raise HttpError(Resp(status), contenido.encode())

    class Vid:
        def insert(self, **k):
            return Ins()

    class YT:
        def videos(self):
            return Vid()
    monkeypatch.setattr(UP, "hay_credenciales", lambda: True)
    monkeypatch.setattr(UP, "youtube", lambda: YT())
    monkeypatch.setattr("googleapiclient.http.MediaFileUpload", lambda *a, **k: None)
    with pytest.raises(UP.ErrorSubida) as e:
        UP.subir("x.mp4", {"title": "t", "description": "d", "tags": []}, dt.datetime.now(dt.timezone.utc))
    return e.value.tipo


@pytest.mark.parametrize("status,contenido,tipo", [
    (403, '{"error":{"errors":[{"reason":"quotaExceeded"}]}}', "cuota"),
    (400, '{"error":{"errors":[{"reason":"uploadLimitExceeded"}]}}', "cuota"),
    (401, '{"error":"invalid_grant"}', "auth"),
    (403, '{"error":"forbidden"}', "auth"),
    (500, '{"error":"backend"}', "otro"),
])
def test_clasifica_errores(monkeypatch, status, contenido, tipo):
    assert falla_con(monkeypatch, status, contenido) == tipo


def test_sin_credenciales_no_llama_a_youtube(monkeypatch):
    monkeypatch.setattr(UP, "hay_credenciales", lambda: False)
    with pytest.raises(UP.ErrorSubida) as e:
        UP.subir("x.mp4", {}, dt.datetime.now(dt.timezone.utc))
    assert e.value.tipo == "sin_credenciales"


def test_publish_at_en_formato_rfc3339_utc(monkeypatch):
    visto = {}

    class Ins:
        def execute(self):
            return {"id": "abc"}

    class Vid:
        def insert(self, part, body, media_body):
            visto.update(body)
            return Ins()
    monkeypatch.setattr(UP, "hay_credenciales", lambda: True)
    monkeypatch.setattr(UP, "youtube", lambda: type("Y", (), {"videos": lambda s: Vid()})())
    monkeypatch.setattr("googleapiclient.http.MediaFileUpload", lambda *a, **k: None)
    cuando = dt.datetime(2026, 12, 8, 15, 7, tzinfo=dt.timezone.utc)
    assert UP.subir("x.mp4", {"title": "t", "description": "d", "tags": []}, cuando) == "abc"
    assert visto["status"]["publishAt"] == "2026-12-08T15:07:00Z" and visto["status"]["privacyStatus"] == "private"
