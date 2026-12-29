"""Título, descripción y tags honestos y variados para cada video (sin clickbait falso).
Todo sale del catálogo (o de la variante aprobada): la mecánica real del video, su serie numerada y un CTA."""
import random
import re
from sistema.comun import catalogo, combos

BASE_TAGS = ["satisfying", "physics simulation", "satisfying video", "oddly satisfying", "ball simulation",
             "asmr physics", "shorts", "satisfying physics"]
CTA = ["Which machine should come next? Tell me in the comments.", "Subscribe to see the next part of the series.",
       "Guess the final number before it ends.", "Watch it again: the end loops into the start.",
       "Should the next one be ×3? Comment below."]


def rellenar(texto, vals):
    """Reemplaza {clave} con los genes del video; None si queda alguna sin valor (ese título no se usa)."""
    faltan = [k for k in re.findall(r"\{(\w+)\}", texto) if vals.get(k) is None]
    if faltan:
        return None
    return re.sub(r"\{(\w+)\}", lambda m: (f"{int(v):,}" if str(v := vals[m.group(1)]).isdigit() else str(v)), texto)


def hacer(genoma, parte, usados=()):
    """`usados`: títulos base de los últimos videos del canal (fase 0, 29/12): uno ya usado no se repite mientras haya otro."""
    fmt = catalogo()[genoma["formato"]]
    combo = next((c for c in combos(False) if c["id"] == genoma.get("combo")), None)
    titulos = (combo or {}).get("titulos") or fmt["titulos"]
    r = random.Random(genoma["seed"])
    serie = (combo or {}).get("serie") or fmt.get("serie") or genoma["formato"]
    vals = {"parte": parte, **{k: v for k, v in (fmt.get("viral") or {}).items() if isinstance(v, (int, str))},
            **(genoma.get("pagina") or {})}
    i0 = (genoma.get('titulo') or 0) % len(titulos)
    opciones = [t for t in (rellenar(titulos[(i0 + j) % len(titulos)], vals) for j in range(len(titulos))) if t]
    usados = list(usados)
    libres = [t for t in opciones if t not in usados]
    # si todos se usaron, el que hace más que no sale
    base = (libres or sorted(opciones, key=lambda t: max(i for i, u in enumerate(usados) if u == t)) or [serie])[0]
    titulo = f"{base} | {serie} #{parte}"
    if len(titulo) > 90:
        titulo = base[:88]
    mecanica = (combo or {}).get("mecanica") or fmt["mecanica"]
    desc = (f"{mecanica}\n\n{serie} — part {parte}. {r.choice(CTA)}\n\n"
            "100% generated with code: physics, drawing and sound made by us. No AI video, no third-party footage or music.\n"
            "#satisfying #physics #shorts")
    if fmt.get("creditos"):   # fotos de terceros (batalla de famosos): se acredita la fuente
        desc += "\n\nPhotos: Wikipedia / Wikimedia Commons (main photo of each person's article). Fan-made, not affiliated with or endorsed by the people shown."
    tags = BASE_TAGS + fmt.get("tags", []) + (combo or {}).get("tags", [])
    r.shuffle(tags)
    return {"title": f"{titulo} #shorts"[:100], "description": desc[:4900], "tags": list(dict.fromkeys(tags))[:15]}
