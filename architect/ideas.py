"""Ideas de ganchos y títulos con la API de Claude (opcional, centavos por semana).
Nunca escribe código ni toca física: solo texto dentro de lo que el video realmente muestra.
Sin ANTHROPIC_API_KEY (o si falla) devuelve [] y el Arquitecto sigue sin esto."""
import json, os

ESQUEMA = {"type": "object", "additionalProperties": False, "required": ["ideas"], "properties": {"ideas": {
    "type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["angulo", "hooks", "titulos"],
                               "properties": {"angulo": {"type": "string"},
                                              "hooks": {"type": "array", "items": {"type": "string"}},
                                              "titulos": {"type": "array", "items": {"type": "string"}}}}}}}

SISTEMA = """You write on-screen hooks and titles for a YouTube Shorts channel of code-generated satisfying physics videos.
Rules: describe only what really happens in the video (no fake promises). Hooks: 3 to 8 words, English,
wrap 1 or 2 key words in *asterisks* to highlight them, ask a question or set a clear goal (a number, a winner, "will it…?").
Titles: under 60 characters, concrete number or result when possible, no emojis, no ALL CAPS sentences."""


def pedir(formato, fmt, radar_titulos, ganadores, n=2, modelo="claude-opus-5-5"):
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return []
    try:
        import anthropic
        client = anthropic.Anthropic()
        prompt = (f"Video mechanic: {fmt['mecanica']}\nExisting hooks (do not repeat): {fmt.get('hooks', [])}\n"
                  f"Existing titles (do not repeat): {fmt.get('titulos', [])}\n"
                  f"Hooks/titles that performed best on our channel: {ganadores}\n"
                  f"Titles of this week's top videos in the niche (for patterns, never copy): {radar_titulos[:15]}\n\n"
                  f"Give {n} different angles. Each angle: 4 hooks and 3 titles.")
        r = client.beta.messages.create(
            model=modelo, max_tokens=4000, betas=["server-side-fallback-2026-07-01"], fallbacks="default",
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": ESQUEMA}},
            system=SISTEMA, messages=[{"role": "user", "content": prompt}])
        if r.stop_reason in ("refusal", "max_tokens"):
            return []
        txt = next(b.text for b in r.content if b.type == "text")
        return json.loads(txt)["ideas"]
    except Exception as e:
        print("ideas: la API de Claude no respondió, sigo sin ideas nuevas:", repr(e)[:200])
        return []
