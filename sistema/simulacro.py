"""SIMULACRO: prueba todo el sistema de punta a punta sin YouTube ni Claude y sin tocar los datos reales.

    python -m sistema.simulacro          (~2 min: graba videos de 3 s)

Corre en una carpeta aparte (out/simulacro/) y revisa: genoma y anti-repetición, gerente (grabar + QC + metadatos),
aprendizaje con métricas inventadas, que el gerente use los pesos, radar con datos inventados, juez del Arquitecto
y el alta de un formato. Si algo falla, termina con error y dice qué."""
import datetime as dt, json, os, random, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIM = os.path.join(ROOT, "out", "simulacro")
ENV = {**os.environ, "SISTEMA_DATOS": SIM}
for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN", "YT_API_KEY", "ANTHROPIC_API_KEY"):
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
    os.environ["SISTEMA_DATOS"] = SIM
    from sistema import genoma as G
    from sistema.comun import config, leer, guardar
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
    hs = horarios(cfg, 5, dt.datetime.now(dt.timezone.utc))
    print(f"  horarios de hoy: {[h.strftime('%d %H:%M') for h in hs]}")
    if len(hs) != 5 or hs != sorted(hs):
        fallas.append("horarios")

    paso("Gerente: 2 videos de 3 s, sin subir", ["sistema.gerente", "--simulacro"])
    h = leer(os.path.join(SIM, "history.json"), [])
    if len(h) != 2:
        fallas.append("el gerente no anotó 2 videos")
    # simula que se subieron hace 8 días para que el aprendizaje los lea
    extra = []
    for i in range(6):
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
    paso("Arquitecto (sin clave de Claude: debe avisar y no romper)", ["architect.propose", "--dur", "3"])
    paso("Alta de un formato (capas_x2, 3 s)", ["sistema.alta", "capas_x2", "--dur", "3"])

    print("\n" + ("✅ SIMULACRO OK" if not fallas else f"❌ FALLÓ: {fallas}") + f"   (resultados en {SIM})")
    print(open(os.path.join(SIM, "sistema", "ESTADO.md")).read())
    sys.exit(1 if fallas else 0)


if __name__ == "__main__":
    main()
