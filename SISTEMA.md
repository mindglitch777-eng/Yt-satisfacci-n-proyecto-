# SISTEMA v2: fábrica que aprende sola

> Este archivo manda sobre `PLAN_10_FORMATOS.md`. Los 9 formatos aprobados NO se reprograman: se graban y se vuelven piezas.

## La idea en una línea
**Estudiar** qué explota → **convertirlo en reglas medidas** → **el Arquitecto arma formatos** con piezas que cumplen esas reglas → **producir y subir** → **medir cómo le fue** → reajustar. Todo el ciclo se repite cada día.

```
 ┌─ 1. RADAR (semanal) ──────────┐    ┌─ 2. LABORATORIO ───────────────┐
 │ YouTube Data API: canales del │    │ referencias → measure.py →      │
 │ nicho, outliers, títulos      │───▶│ MEDIDAS.md + target.json +      │
 │ + grabaciones del usuario     │    │ REGLAS.json (leyes virales)     │
 └───────────────────────────────┘    └──────────────┬──────────────────┘
                                                     ▼
 ┌─ 5. APRENDIZAJE (diario) ─────┐    ┌─ 3. ARQUITECTO ─────────────────┐
 │ YouTube Analytics por video → │    │ piezas (máquina, regla, arena,  │
 │ pesos de cada pieza (bandit)  │───▶│ final, piel, sonido) → candidato│
 └──────────────▲────────────────┘    │ → simulación → JUEZ (REGLAS)    │
                │                     └──────────────┬──────────────────┘
                │                     ┌─ 4. FÁBRICA (2×día) ────────────┐
                └─────────────────────│ grabar 60 fps + audio → QC →    │
                                      │ título/descr. → subir           │
                                      └─────────────────────────────────┘
```

---

## 1. RADAR: estudio de viralidad (semanal, automático)
`research/radar.py`, en un workflow semanal, con la YouTube Data API (`YT_API_KEY`):
- **Semillas:** los canales del nicho (`research/canales.json`, se arranca con los de `ANALISIS_VIRALES_2026-11-30.md`) y búsquedas por palabras clave ("satisfying ball", "balls multiply", "physics simulation shorts"…).
- **Por video:** vistas, fecha, duración, título y canal (suscriptores).
- **Puntajes:**
  - `velocidad` = vistas / días desde la subida;
  - `outlier` = vistas del video / mediana de vistas del canal;
  - `explosión de canal nuevo` = canal de menos de 60 días con un video de más de 1M.
- **Salida:** `research/radar/AAAA-SS.json` y un resumen `RADAR.md` con el top 20 de outliers de la semana, sus links completos y qué mecánica parecen usar (título más miniatura).
- **TikTok y la IA de YouTube Studio no se pueden consultar desde el runner.** El usuario graba o saca capturas de lo que marca el radar o de lo que ve en TikTok y las sube a `reference/videos/raw/`. Eso dispara el laboratorio.

## 2. LABORATORIO: de un video viral a reglas medidas
Para cada referencia nueva: `tools/motion/measure.py`, más OCR del contador (ya usado en carrera, sierra y capas), da la siguiente ficha:
- **Ritmo:** golpes por segundo, aceleración e intervalos.
- **Recompensa:** segundo del primer premio y casi-errores antes.
- **Curva del contador:** valores por segundo, tipo (×2, ×3, +N) y valor final.
- **Clímax:** segundo de lleno o explosión, y duración.
- **Física:** gravedad, velocidad constante sí/no, si las bolas se achican.
- **Pantalla:** texto (líneas, colores), contador y tamaño de la arena.

Todo eso se escribe en `reference/formats/<x>/MEDIDAS.md` y `target.json`.

**`REGLAS.json`**: las leyes que se repiten en lo viral, con su rango medido. Hoy, de las 9 referencias:

| Regla | Rango medido |
|---|---|
| hook | algo moviéndose en el cuadro 1; texto de 1–2 líneas arriba, 3–8 palabras con 1–2 resaltadas |
| primer premio | 4,5–10,5 s, con 2 casi-errores naturales antes |
| crecimiento | exponencial; ritmo que acelera ×0,75–0,9 por golpe |
| clímax | 28–65 s; termina en explosión, lleno, revelación o loop |
| física | nada atraviesa nada; nada aparece de la nada; nada queda trabado |
| visual | bolas siempre visibles (radio mínimo); 60 fps |
| audio | un sonido por evento, nota que sube con la tensión, -14 LUFS |

Las reglas se recalculan cada vez que se mide una referencia nueva.

## 3. ARQUITECTO: crea formatos nuevos que cumplen las reglas
### 3a. Piezas
Los 9 formatos se desarman en módulos JS con una interfaz común (`init / step / draw / events`). Viven en `architect/parts/`:

| Tipo | Piezas actuales |
|---|---|
| **Máquina** | prensa, mandíbulas en cruz, sierra con rampas, tijera, caja en L, perforador de capas, pastilla ×2, focos de elipse |
| **Arena** | caja con chaflanes, círculo, elipse, columnas, caja alta |
| **Regla de multiplicación** | ×2, ×3, +N, dividir en el foco, perforar 2^k |
| **Final** | explosión, caja llena, revelación, loop, ganador de la carrera |
| **Piel** | colores, personajes (leyendas, brainrots, países, fútbol), canción de dominio público, textos |
| **Sonido** | golpe, crujido, pop pentatónico, canción-recompensa, phonk propio |

Combinación = **genoma**. Ejemplo: `{máquina: sierra, arena: elipse, regla: ×3, final: lleno, piel: brainrots}`. Así salen formatos que nadie hizo, con física y ritmo ya probados.

### 3b. Generador
`architect/propose.py` elige combinaciones según los pesos del aprendizaje (90%) más exploración (10%). Si hay clave de la API de Claude, le pide 5 ideas de giro y textos dentro de las piezas que existen. Cuesta centavos por día y nunca escribe código de física.

### 3c. Juez automático (antes de grabar nada)
Simula el candidato sin pantalla y lo rechaza si rompe una regla de `REGLAS.json`:
- primer premio fuera de rango;
- curva no exponencial;
- clímax fuera de 28–65 s;
- algo que atraviesa paredes o queda trabado;
- bolas menores al radio mínimo;
- algo que aparece sin causa.

Solo pasan los que cumplen todo. Para las combinaciones el lanzamiento inicial se elige simulando (`pickStart`), como en la prensa.

### 3d. Lo que no inventa solo
Una **máquina nueva** (una mecánica que no existe en las piezas) no se programa sola: requiere referencia, laboratorio y Claude Code, y el usuario la aprueba. El Arquitecto sí avisa cuándo hace falta una: si el radar ve un outlier cuya mecánica no está en las piezas, lo anota en `RADAR.md` como **"pieza que falta"**.

## 4. FÁBRICA (2 veces por día, GitHub Actions)
1. Toma el genoma del Arquitecto.
2. `render/record.py` lo graba en Chromium headless con reloj virtual: cuadro a cuadro a 60 fps, 1080×1920, más audio en OfflineAudioContext, normalizado a -14 LUFS. Graba exacto aunque el runner sea lento.
3. Control de calidad sobre 6 cuadros: que no estén negros, que nada esté fuera de la arena y que el texto no esté cortado. En el audio: sin clipping. Si falla, no se sube.
4. Metadatos variados y honestos (`publish/metadata.py`), en series numeradas ("Which legend reaches the center? #4").
5. Subida (`publish/upload.py`). Sin credenciales, queda como artifact del workflow.
6. Se guarda el genoma más el ID del video en `history.json`. Anti-repetición: distancia contra los últimos 50.

**Puerta humana opcional:** cada combinación **nueva** (nunca publicada) sale primero como PR con el MP4 y el usuario la aprueba desde el celular. Las combinaciones ya aprobadas salen solas.

## 5. APRENDIZAJE (diario)
`growth/learn.py` usa YouTube Analytics (con el mismo refresh token) y, a las 48 h y a los 7 días de cada video, lee:
- vistas;
- `averageViewPercentage` (retención);
- `averageViewDuration`;
- suscriptores ganados;
- likes y comentarios.

Calcula un **puntaje** = retención × log(vistas) + suscriptores ganados × peso. Le da crédito a cada pieza del genoma (bandit: Thompson sampling) y actualiza `growth/weights.json`. Sube el peso de lo que retiene, baja el de lo que no, y mantiene 10% de exploración.

Una vez por semana escribe `growth/REPORTE.md`: qué piezas ganan, qué videos superaron 2× la mediana y qué probar. Ese reporte, más el `RADAR.md`, es lo que el usuario lee desde el celular.

## Estado de la construcción (02/12)
Hecho y probado con `python -m sistema.simulacro`: grabador (`render/`), catálogo + genoma + anti-repetición + QC + Gerente (`sistema/`),
metadatos y subida (`publish/`), aprendizaje (`growth/learn.py`), radar (`research/radar.py`), Arquitecto con juez (`architect/`)
y los 5 workflows. Manejo diario: `MANUAL.md`. Falta: alta de los 8 formatos (workflow "Alta de formato") y el paso 6 (piezas → híbridos).

## Orden de construcción (cada paso se prueba antes del siguiente)
1. **Grabador** (`render/record.py`) con Capas ×2 → mandar 6 cuadros y el MP4 al usuario → OK.
2. Grabar los otros 8 formatos tal cual.
3. **Fábrica + subida + `history.json`** (los 9 formatos como están, rotando).
4. **Aprendizaje**: Analytics y pesos (necesita los primeros videos publicados).
5. **Radar** semanal.
6. **Piezas**: desarmar los 9 formatos en módulos sin cambiar su comportamiento. Test: el módulo y la página original dan los mismos cuadros.
7. **Juez + Arquitecto**: combinaciones nuevas, con puerta humana.

## Reglas
- No cambiar física, tiempos ni diseño de lo aprobado. Solo se agrega semilla, reloj virtual, modo render y la interfaz de piezas.
- Nada de audio ni imágenes de terceros. Canciones solo de dominio público. Personajes dibujados por código.
- 2 videos por día. Títulos honestos. Cada video con algo propio (combinación, piel o giro): eso protege el YPP.
- Secrets solo por variables de entorno: `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`, `YT_API_KEY` y, opcional, `ANTHROPIC_API_KEY`.
