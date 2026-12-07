# ARQUITECTURA v3 — fábrica 100% código, sin IA

> Manda sobre SISTEMA.md donde se contradigan. Principios:
> 1. **Cero IA en funcionamiento.** Ni Claude ni ningún modelo. Todo lo decide código determinista con datos.
> 2. **Solo servicios gratis:** YouTube Data API (10.000 unidades/día), YouTube Analytics, GitHub Actions (repo público = minutos ilimitados).
> 3. **Humano solo en la revisión:** aprobar o rechazar PRs desde el celular. Nada más.
> 4. **Cada sistema tiene pruebas automáticas** y un CI que no deja mergear nada que las rompa.
> 5. Claude Code solo se usa para **construir** esto (por fases), nunca para operarlo.

## El problema que resuelve v3
v2 graba bien, pero solo varía colores y textos de 1 formato: YouTube lo vería como contenido repetitivo,
y el "Arquitecto" no tenía con qué crear formatos nuevos sin IA. v3 agrega lo que faltaba:
**un motor de formatos por piezas, un minero de ideas con datos y un juez que mide lo "satisfactorio" con números.**

## Los 12 sistemas

| # | Sistema | Qué hace (algoritmo) | Entrada → salida | Pruebas | Estado |
|---|---|---|---|---|---|
| 1 | **Radar** | YouTube Data API: búsquedas + canales semilla, cada semana. Acumula un **dataset histórico** (no solo el top de la semana) | API → `research/dataset.jsonl` | datos fijos de prueba, cuota máxima | v2 (ampliar) |
| 2 | **Minero de patrones** | Extrae rasgos de cada título (número, "vs", pregunta, ×N, mecánica, largo, emoji), regresión ridge (numpy) contra log(vistas/día) y tendencia semana a semana por mecánica | dataset → `research/patrones.json` (qué rasgo suma cuántas vistas) | dataset sintético con efecto conocido: el minero tiene que encontrarlo | **nuevo** |
| 3 | **Motor de ideas** | Gramática con huecos + patrones ganadores + datos reales del genoma ("1 ball vs {N} layers", "Every {evento} = ×{k}") → cientos de ganchos y títulos, rankeados por el puntaje del minero. Siempre honestos porque los datos salen del video | patrones + genoma → ganchos/títulos | que todo gancho cumpla REGLAS (3–8 palabras, 1–2 resaltadas, entra en pantalla) y que los números coincidan con el video | **nuevo** (reemplaza a Claude) |
| 4 | **Piezas** | Los 9 formatos aprobados desarmados en módulos JS: máquina, arena, regla de multiplicación, final, piel, sonido | páginas → `architect/parts/*.js` | **cuadros idénticos** a la página original con la misma semilla | **nuevo** |
| 5 | **Compositor** | Una página genérica que arma un formato con piezas + genes (bola, cantidad, ritmo, ×2/×3, arena, final, piel brainrot dibujada por código). Paso fijo, determinista, `pickStart` para casi-errores | genoma → página jugable | determinismo (misma semilla = mismos cuadros), sin fugas | **nuevo** |
| 6 | **Juez** | Simula sin pantalla y mide: **física** (nada fuera de la arena, nada atraviesa, nada trabado, radio mínimo, el contador sigue la regla) y **satisfacción** (primer premio, escalada del ritmo, curva exponencial, clímax, cambio visual continuo, densidad de sonido que sube) | candidato → puntaje + rechazos | candidatos rotos a propósito tienen que ser rechazados | v2 básico → **completo** |
| 7 | **Arquitecto** | Elige combinaciones de piezas según pesos (90%) + exploración (10%) + mecánicas en tendencia del minero; pasa por el juez; los mejores van a PR | piezas + pesos + patrones → PR semanal | que nunca proponga algo ya publicado ni algo que el juez rechazó | v2 → **real** |
| 8 | **Grabador** | Chromium headless, reloj virtual, 60 fps, audio offline a -14 LUFS | página → MP4 | ✅ hecho | hecho |
| 9 | **Control de calidad** | Cuadros negros o congelados, sonido, clipping, LUFS + (nuevo) texto dentro de pantalla y bolas dentro de la arena con los eventos del juez | MP4 → pasa/no pasa | ✅ + videos rotos a propósito | hecho (ampliar) |
| 10 | **Gerente** | Elige el genoma del día (Thompson + anti-repetición sobre genes de **mecánica**, no solo color), graba, QC, metadatos, programa | todo → videos programados | simulacro | hecho (ampliar genes) |
| 11 | **Aprendizaje** | Analytics a 48 h y 7 días → puntaje → pesos por pieza (Beta/Thompson), recalculado desde cero cada día | métricas → `weights.json` + `REPORTE.md` | métricas sintéticas con ganador conocido: tiene que encontrarlo | hecho (prueba de convergencia) |
| 12 | **Laboratorio** | Referencias nuevas → `measure.py` → `MEDIDAS` + recalcula `REGLAS.json` solo | video → reglas | ya existe `tools/motion` | conectar |

**Revisión humana (lo único tuyo):** PR de formatos nuevos (sábados), PR de altas, y leer `ESTADO.md`, `REPORTE.md` y `RADAR.md`.

## Cómo se ve "satisfactorio" con números (lo mide el juez, sin IA)
- Primer premio entre 0,2 y 10,5 s, con 0–3 casi-errores antes (medido en los virales).
- Ritmo que acelera: cada intervalo entre premios ×0,6–1,0 del anterior.
- Contador exponencial o con meta clara; clímax entre 27 y 66 s.
- Algo cambia en pantalla todo el tiempo (diferencia entre cuadros por encima de un mínimo en todo el video).
- Densidad de eventos de sonido que sube hacia el clímax, y silencio corto antes del final.
- Física limpia: cero fugas, cero atravesamientos, cero bolas trabadas, radio mínimo visible.
Los umbrales salen de `REGLAS.json`, que el laboratorio recalcula con cada referencia medida.

## Por qué cada video va a ser distinto de verdad
Genoma v3 = **máquina × arena × regla × final × piel/personaje × ritmo (curva del Pacer) × gancho × sonido**.
Con 9 máquinas, 5 arenas, 4 reglas, 4 finales, 10 pieles brainrot y 5 curvas salen ~36.000 combinaciones de mecánica,
antes de contar ganchos y colores. La anti-repetición mide distancia sobre **mecánica y personajes** (peso alto) y
sobre color y texto (peso bajo), así que nunca salen dos videos que sean "el mismo con otro color".

## Pruebas y CI
- `pytest` por sistema (carpeta `tests/`) + `python -m sistema.simulacro` de punta a punta.
- Workflow **CI** en cada PR: si algo falla, no se puede mergear (protege también de cambios propios).
- Simulacro nocturno: si se rompe algo, GitHub te manda un mail.

## Fases de construcción (una sesión de Claude Code cada una, en este orden)
1. **Base sin IA + pruebas:** sacar Claude (hecho), carpeta `tests/` con pruebas de lo que ya existe, workflow CI, juez completo de física y satisfacción.
2. **Radar con dataset + minero de patrones + motor de ideas** (reemplaza a Claude para ganchos y títulos).
3. **Piezas:** desarmar 3 formatos (prensa, sierra, mandíbulas) con prueba de cuadros idénticos.
4. **Compositor + pieles brainrot** dibujadas por código + Arquitecto real (primeros híbridos).
5. **Piezas de los otros 6 formatos** + laboratorio conectado a REGLAS.
Hasta terminar la fase 4, la fábrica conviene dejarla **apagada** o en 1 video por día: con un solo formato, más videos solo suman riesgo de "contenido repetitivo".

## Decisiones abiertas (las cierra el usuario)
1. **Música:** CLAUDE.md dice "sin música de fondo", pero 5 formatos aprobados traen phonk propio. ¿Se respeta la regla (apagada siempre) o queda como gen?
2. **Brainrots:** ¿todas las piezas llevan piel brainrot dibujada por código, o es una piel más entre otras (colores, países, fútbol)?
3. **Mientras se construye:** ¿fábrica apagada o 1 video por día con los formatos que se vayan activando?
