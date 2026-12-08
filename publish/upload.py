"""Subida a YouTube con publicación programada (publishAt). Credenciales SOLO por variables de entorno:
YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (el token tiene que tener los permisos de tools/obtener_token.py).

Errores clasificados para que el gerente decida: 'sin_credenciales', 'cuota' (se reintenta mañana),
'auth' (token vencido o revocado: avisa en ESTADO.md), 'otro'."""
import os

SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.readonly",
          "https://www.googleapis.com/auth/yt-analytics.readonly"]


class ErrorSubida(Exception):
    def __init__(self, tipo, msg):
        super().__init__(msg)
        self.tipo = tipo


def hay_credenciales():
    return all(os.environ.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"))


def credenciales():
    from google.oauth2.credentials import Credentials
    return Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"],
                       client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token")


def youtube():
    from googleapiclient.discovery import build
    return build("youtube", "v3", credentials=credenciales(), cache_discovery=False)


def subir(mp4, meta, publicar_en):
    """Sube privado con publishAt (UTC, datetime aware). Devuelve el id del video."""
    if not hay_credenciales():
        raise ErrorSubida("sin_credenciales", "faltan YT_CLIENT_ID / YT_CLIENT_SECRET / YT_REFRESH_TOKEN")
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload
    from google.auth.exceptions import RefreshError
    body = {"snippet": {"title": meta["title"], "description": meta["description"], "tags": meta["tags"], "categoryId": "24"},
            "status": {"privacyStatus": "private", "publishAt": publicar_en.strftime("%Y-%m-%dT%H:%M:%SZ"),
                       "selfDeclaredMadeForKids": False, "containsSyntheticMedia": False}}
    try:
        r = youtube().videos().insert(part="snippet,status", body=body,
                                      media_body=MediaFileUpload(mp4, chunksize=8 * 1024 * 1024, resumable=True)).execute()
        return r["id"]
    except RefreshError as e:
        raise ErrorSubida("auth", f"el refresh token no sirve más: {e}")
    except HttpError as e:
        txt = f"{e} {getattr(e, 'content', b'').decode(errors='ignore')}"   # el motivo real viene en el cuerpo JSON
        if "quotaExceeded" in txt or "uploadLimitExceeded" in txt or e.resp.status == 429:
            raise ErrorSubida("cuota", txt[:300])
        if e.resp.status in (401, 403):
            raise ErrorSubida("auth", txt[:300])
        raise ErrorSubida("otro", txt[:300])
