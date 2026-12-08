"""Genera el YT_REFRESH_TOKEN con TODOS los permisos que usa el sistema (subir, leer el canal y Analytics).
Correr UNA vez en tu compu (necesita navegador):
    pip install google-auth-oauthlib
    python tools/obtener_token.py client_secret.json
y pegar el token que imprime en GitHub → Settings → Secrets → Actions → YT_REFRESH_TOKEN.
client_secret.json se baja de Google Cloud Console → APIs → Credenciales → ID de cliente OAuth (tipo "Escritorio")."""
import sys
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.readonly",
          "https://www.googleapis.com/auth/yt-analytics.readonly"]
flow = InstalledAppFlow.from_client_secrets_file(sys.argv[1] if len(sys.argv) > 1 else "client_secret.json", SCOPES)
cred = flow.run_local_server(port=0, access_type="offline", prompt="consent")
print("\nYT_CLIENT_ID     =", cred.client_id)
print("YT_REFRESH_TOKEN =", cred.refresh_token)
