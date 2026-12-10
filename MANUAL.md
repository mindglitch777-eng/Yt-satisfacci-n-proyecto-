# MANUAL — cómo se maneja la fábrica (sin Claude)

Todo corre solo en GitHub Actions. Vos solo **mirás 3 archivos** y **apretás merge** en algunos PR.

## Qué pasa solo, y cuándo (hora Argentina)
| Cuándo | Workflow | Qué hace | Qué deja |
|---|---|---|---|
| Todos los días 05:43 | **Aprendizaje** | lee YouTube Analytics de cada video a las 48 h y a los 7 días y recalcula qué piezas rinden | `growth/REPORTE.md`, `growth/weights.json` |
| Todos los días 06:17 | **Fábrica** | el Gerente elige N genomas (anti-repetición + pesos), graba a 60 fps, QC, título y descripción, y los programa en YouTube | videos programados, Release con los MP4, `history.json` |
| Viernes 07:23 | **Radar** | busca outliers del nicho con la Data API y marca "piezas que faltan" | `RADAR.md` |
| Sábado 08:37 | **Arquitecto** | propone formatos nuevos, los graba, los juzga contra `sistema/REGLAS.json` y abre un PR | PR "Formatos nuevos" |
| Cuando vos quieras | **Alta de formato** | graba un formato del catálogo y abre un PR para activarlo | PR "Alta del formato X" |

## Lo que leés desde el celular
1. `sistema/ESTADO.md`: si algo se rompió, dice qué y cómo arreglarlo (ej. token vencido).
2. `growth/REPORTE.md`: qué piezas ganan, qué videos superaron 2× la mediana y qué probar.
3. `RADAR.md`: qué explota en el nicho y qué **pieza falta** (eso es lo único que pide una sesión con Claude Code).

Si un workflow falla, GitHub te manda un mail. Las **Pruebas** (49) corren en cada cambio y el simulacro completo todas las noches.

## Lo que hacés vos
- **Aprobar formatos nuevos (sábados):** abrir el PR → ver los 6 cuadros y el MP4 (link en el PR) → *Merge* = aprobado, *Close* = rechazado.
- **Activar los formatos que ya tenés:** Actions → "Alta de formato" → Run workflow → id (ej. `prensa_x3`). Llega un PR con la muestra: merge = entra en la rotación.
  Ids: `prensa_x3`, `mandibulas_x3`, `sierra_x2`, `tijera_ritmo`, `elipse_luz`, `carrera_pisos`, `quien_llega`, `messi_prime`, `cancion`.
- **Subir un formato nuevo programado por vos:** copiar el HTML en `reference/formats/<x>/`, agregar su entrada en `sistema/catalogo.json`
  (copiar la de `capas_x2`, con `"estado": "pendiente"`) y correr "Alta de formato".

## Perillas (`sistema/config.json`)
- `videos_por_dia`: 3 (máximo 5 o 6: la cuota de YouTube permite ~6 subidas por día).
- `horarios_publicacion`: se usan los primeros N.
- `antirrepeticion.distancia_minima`: más alto = videos más distintos entre sí (necesita más formatos y ganchos).
- `exploracion`: 0.10 = 10% de los videos prueban cosas nuevas aunque no sean las que mejor rinden.

## Credenciales (GitHub → Settings → Secrets and variables → Actions)
| Secret | Para qué | Si falta |
|---|---|---|
| `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN` | subir y leer Analytics | los MP4 quedan en el Release y se suben solos cuando los cargues |
| `YT_API_KEY` | radar | el radar no corre |

El refresh token tiene que tener permiso de **Analytics**: generalo con `python tools/obtener_token.py client_secret.json` en tu compu.
**YouTube bloquea en privado los videos subidos por proyectos de API no verificados:** pedir la auditoría en https://support.google.com/youtube/contact/yt_api_form (mientras tanto se publican a mano).
Además: Settings → Actions → General → **"Allow GitHub Actions to create and approve pull requests"** (para los PR del Arquitecto y del Alta).

## Escenarios que ya están resueltos
- Cuota de YouTube agotada o token vencido → los videos quedan como `sin_subir` y se suben solos en la próxima corrida.
- Video que falla el QC (negro, congelado, sin sonido, clipping, fuera de -14 LUFS, cuadros faltantes) → se regraba con otra semilla y, si sigue fallando, se cambia de genoma.
- Pocas combinaciones libres → la anti-repetición se relaja de a poco y lo avisa en ESTADO.md (señal de que hay que activar más formatos).
- Corte a mitad de corrida → `history.json` se guarda después de cada video.

## Probar todo sin YouTube ni Claude
`python -m sistema.simulacro` (unos 2 min, en `out/simulacro/`, no toca nada real).

## Funcionamiento sin IA
Ningún paso usa IA ni APIs pagas: solo código, YouTube Data/Analytics (gratis) y GitHub Actions (gratis en repo público).
Claude Code solo se usa para construir las fases de `ARQUITECTURA_V3.md`.

## Autonomía: cómo decide solo (desde 08/12/2026)
1. **Vara de satisfacción** (`sistema/vara.py`): mide en cada MP4 el movimiento en el frame 1, los golpes por segundo,
   la escalada de tensión, el momento del clímax, los huecos aburridos, el llenado visual y la variedad del ritmo.
   Los rangos salen de los 16 virales de referencia y los 10 videos del canal (`python -m sistema.vara --calibrar`).
   - Piso diario `qc.vara_piso` (0.6): por debajo, el video está roto y no se sube.
   - Umbral para variantes nuevas (`vara_ref.json → umbral`, ≈0.79): hay que estar a la altura del 90% de los virales.
2. **Arquitecto** (sábados): combina las perillas reales de cada página (`genes_pagina` del catálogo, con títulos que dicen
   el número real), graba, juzga (QC + REGLAS + vara) y lo que pasa entra **a prueba** en `combos.json`.
3. **Cupo**: como mucho `pruebas_por_dia` (1) de los 5 videos diarios es una variante a prueba.
4. **Aprendizaje**: con ≥3 videos medidos, una variante que rinde ≥90% de su formato base queda **aprobada**;
   si rinde <70% queda **retirada**; a los 6 videos se decide sí o sí (≥80% = aprobada). Umbrales en `config.pruebas`.
5. ¿Querés volver a aprobar a mano? `"aprobacion_humana": true` en `sistema/config.json` y el arquitecto vuelve a abrir PRs.

## Reglas virales (sección D de `reference/virales/FORMATOS_VIRALES.md`)
- **D1** `sistema/alta.py` no da de alta un formato sin ficha `viral` en el catálogo: `ref` (captura en `reference/virales/`), `timeline`, `ganchos` (2 líneas), `contador` con meta y `final`.
- **D2** QC extra (`sistema/ficha.py`): 14–33 s · evento antes del seg 3 · gancho + contador con meta · final en el último 15 % · pHash distinto de lo publicado · paleta a ≥ 60° de los últimos 5 del formato. La página lo cuenta con `window.__ev('hud'|'evento'|'final', {...})`.
- **D3** Cada video deja `release/qc_<formato>.jpg` (referencia arriba, nuestro video abajo, mismos momentos) y se mide la composición (fondo, ancho y alto de la arena). Si no se parece, se rehace con otro formato.
- **D4** 2 videos por día (12:07 y 20:37), de formatos distintos; el mismo formato, máx. 1 vez cada 3 días.
- **D5** Formatos con `viral.piezas_serie`: "PART N" cambia una pieza y anuncia la próxima.
- **D6** El aprendizaje corre cada 3 h: a las 6 h, < 50 vistas → la combinación va a `growth/combinaciones.json` (lista negra); > 1K → ganadora.
- **D7** El radar semanal busca con las 5 frases de la sección D7 y guarda portadas nuevas en `reference/virales/radar/`.
- Transición: `config.qc.virales.modo = "solo_con_ficha"` (los formatos sin ficha siguen con el QC viejo) → pasa a `"estricto"` cuando todos tengan ficha.
