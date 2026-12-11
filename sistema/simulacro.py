"""SIMULACRO: prueba todo el sistema de punta a punta sin YouTube y sin tocar los datos reales.

    python -m sistema.simulacro          (~2 min: graba videos de 3 s)

Corre en una carpeta aparte (out/simulacro/) y revisa: genoma y anti-repetición, gerente (grabar + QC + metadatos),
aprendizaje con métricas inventadas, que el gerente use los pesos, radar con datos inventados, juez del Arquitecto
y el alta de un formato. Si algo falla, termina con error y dice qué."""
import datetime as dt, json, os, random, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIM = os.path.join(ROOT, "out", "simulacro")
COMBOS_SIM = os.path.join(SIM, "combos.json")          # el arquitecto escribe solo: nunca tocar el combos.json real
ENV = {**os.environ, "SISTEMA_DATOS": SIM, "SISTEMA_COMBOS": COMBOS_SIM}
for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN", "YT_API_KEY"):
    ENV.pop(k, None)
fallas = []


def paso(nombre, cmd):
    print(f"\n▶ {nombre}")
    r = subprocess.run([sys.executable, "-m", *cmd], cwd=ROOT, env=ENV, capture_output=True, text=True)
    salida = "\n".join(l for l in (r.stdout + r.stderr).splitlines() if "worker" not in l and "grabado:" not in l)
    print("  " + salida.strip().replace("\n", "\n  ")[-1500:])
    if r.returncode:
        fallas.append(nombre)
    return r


def main():
    shutil.rmtree(SIM, ignore_errors=True)
    os.makedirs(SIM)
    shutil.copy(os.path.join(ROOT, "sistema", "combos.json"), COMBOS_SIM)
    os.environ["SISTEMA_DATOS"] = SIM
    os.environ["SISTEMA_COMBOS"] = COMBOS_SIM
    from sistema import genoma as G
    from sistema.comun import catalogo, config, leer, guardar
    from sistema.gerente import horarios
    cfg = config()

    print("▶ Genoma y anti-repetición")
    rng, hoy, hist = random.Random(1), [], []
    for _ in range(12):
        g, av = G.elegir(hist, hoy[-3:], rng, cfg)
        hist.append({"genoma": g})
    ds = [G.distancia(hist[i]["genoma"], hist[j]["genoma"]) for i in range(12) for j in range(i)]
    print(f"  12 genomas, distancia mínima entre ellos {min(ds):.2f}, media {sum(ds) / len(ds):.2f}")
    if len({json.dumps(h["genoma"], sort_keys=True) for h in hist}) != 12:
        fallas.append("genomas repetidos")
    n_h = len(cfg["horarios_publicacion"])
    hs = horarios(cfg, n_h, dt.datetime.now(dt.timezone.utc))
    print(f"  horarios de hoy: {[h.strftime('%d %H:%M') for h in hs]}")
    if len(hs) != n_h or hs != sorted(hs):
        fallas.append("horarios")

    paso("Gerente: 2 videos de 3 s, sin subir", ["sistema.gerente", "--simulacro"])
    h = leer(os.path.join(SIM, "history.json"), [])
    if len(h) != 2:
        fallas.append("el gerente no anotó 2 videos")
    # simula que se subieron hace 8 días para que el aprendizaje los lea
    extra = []
    for i in range(6 if h else 0):
        x = json.loads(json.dumps(h[i % len(h)]))
        x["video_id"], x["estado"] = f"SIM{i}", "subido"
        x["publicar_en"] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=8 + i)).isoformat()
        x["genoma"]["tono"] = [0, 90, 200][i % 3]
        extra.append(x)
    guardar(os.path.join(SIM, "history.json"), h + extra)
    paso("Aprendizaje con métricas inventadas", ["growth.learn", "--falso"])
    pesos = leer(os.path.join(SIM, "growth", "weights.json"), {})
    print(f"  genes con peso: {list(pesos)}")
    if "tono" not in pesos:
        fallas.append("el aprendizaje no generó pesos")
    paso("Gerente usando los pesos (1 video)", ["sistema.gerente", "--simulacro", "--n", "1"])
    paso("Radar con datos inventados", ["research.radar", "--falso"])

    print("\n▶ Juez del Arquitecto")
    from architect.propose import juzgar, hook_valido
    ok_hook = hook_valido("Can 1 ball break *2048* layers?", [0.05, 0.25])
    mal_hook = hook_valido("Wow", [0.05, 0.25]) or hook_valido("*a* *b* *c* d e f", [0.05, 0.25])
    bueno = juzgar({}, {"ok": True, "qc": {"x": True}, "seg": 40, "eventos": [{"tipo": "premio", "t": 0.3}, {"tipo": "climax", "t": 33}]})
    malo = juzgar({}, {"ok": True, "qc": {"x": True}, "seg": 90, "eventos": [{"tipo": "climax", "t": 80}]})
    print(f"  hook válido: {ok_hook} · hooks inválidos rechazados: {not mal_hook} · bueno: {bueno or 'pasa'} · malo: {malo}")
    if not ok_hook or mal_hook or bueno or len(malo) != 2:
        fallas.append("juez")
    real_antes = open(os.path.join(ROOT, "sistema", "combos.json")).read()
    paso("Arquitecto: variantes de perillas reales → a prueba sin humano", ["architect.propose", "--dur", "3"])
    pruebas = [c for c in leer(COMBOS_SIM, []) if c.get("estado") == "prueba"]
    print(f"  variantes a prueba: {[c['id'] for c in pruebas]}")
    if not pruebas:
        fallas.append("el arquitecto no dejó variantes a prueba")
    if open(os.path.join(ROOT, "sistema", "combos.json")).read() != real_antes:
        fallas.append("el simulacro tocó el combos.json real")
    hoy, rng = [], random.Random(7)
    for _ in range(cfg["videos_por_dia"]):
        hoy.append(G.elegir([], hoy, rng, cfg)[0])
    n_p = sum(1 for g in hoy if g.get("prueba"))
    print(f"  día simulado: {n_p} de {len(hoy)} videos son variantes a prueba (cupo {cfg.get('pruebas_por_dia', 1)})")
    if n_p > cfg.get("pruebas_por_dia", 1):
        fallas.append("se pasó el cupo de pruebas por día")
    from sistema.ficha import faltantes_ficha
    cat = catalogo(solo_activos=True)
    con_ficha = [f for f in cat if not faltantes_ficha(cat[f])]
    sin_ficha = [f for f in cat if faltantes_ficha(cat[f])]
    if con_ficha:
        # clip de 3 s: hace falta un formato que ya se mueva fuerte en los primeros segundos (la sierra arranca lenta)
        alta_f = next((f for f in ("tijera_ritmo", "versus_mult", "gancho_meta") if f in con_ficha), con_ficha[0])
        paso(f"Alta de un formato ({alta_f}, 3 s)", ["sistema.alta", alta_f, "--dur", "3"])
    if sin_ficha:                                         # D1: sin ficha viral el alta se niega
        print(f"\n▶ D1: el alta rechaza un formato sin ficha ({sin_ficha[0]})")
        r = subprocess.run([sys.executable, "-m", "sistema.alta", sin_ficha[0], "--dur", "3"], cwd=ROOT, env=ENV,
                           capture_output=True, text=True)
        print("  " + (r.stdout + r.stderr).strip()[-300:])
        if r.returncode == 0 or "ficha viral" not in r.stdout + r.stderr:
            fallas.append("D1: el alta aceptó un formato sin ficha")

    print("\n" + ("✅ SIMULACRO OK" if not fallas else f"❌ FALLÓ: {fallas}") + f"   (resultados en {SIM})")
    print(open(os.path.join(SIM, "sistema", "ESTADO.md")).read())
    sys.exit(1 if fallas else 0)


if __name__ == "__main__":
    main()
