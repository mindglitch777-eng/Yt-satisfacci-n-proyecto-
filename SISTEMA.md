# SISTEMA: de las páginas aprobadas a videos subidos solos

> Este archivo manda sobre `PLAN_10_FORMATOS.md`. Los formatos ya están hechos y aprobados por el usuario: NO se reprograman, se graban.

## Los 9 formatos aprobados (fuente de verdad)
Cada uno es una página HTML autocontenida, con física medida, tiempos medidos y audio sintetizado propio (sin derechos):

| Formato | Página | Dura |
|---|---|---|
| Prensa ×3 | `reference/formats/press_15939/prensa_x3.html` | 45 s |
| Mandíbulas ×3 | `reference/formats/jaws_circle_6239/mandibulas_x3.html` | 44 s |
| Carrera 1M vs 100 vs 1 | `reference/formats/race_floors/carrera_1M_100_1.html` | 66 s |
| Sierra ×2 | `reference/formats/saw_bimball/sierra_x2.html` | 66 s |
| Tijera al ritmo | `reference/formats/scissor_beat/tijera_ritmo.html` | 28 s |
| Messi prime | `reference/formats/dodge_box/messi_prime.html` | 45,5 s (loop) |
| Capas ×2 | `reference/formats/layers_x2/capas_x2.html` | 40 s (loop) |
| ¿Reconocés la canción? | `reference/formats/song_bounce/cancion.html` | 62 s |
| Elipse de luz | `reference/formats/light_ellipse/elipse.html` | 31 s |

Pendiente, **no se graba**: `reach_center` (en revisión).
Cada carpeta tiene `MEDIDAS.md`: la lógica no se toca sin leerlo.

Todas las páginas comparten la misma estructura:
- panel con inputs (`#t1`, `#t2`, `#vol`, `#mus`, `#song`, `#split`, `#cap`…);
- botón `#go`, que llama a `start()`;
- física a paso fijo de 1/120 s dentro de `step()`;
- dibujo en `frame()`, con `requestAnimationFrame`;
- `#t=SEG` adelanta y congela, para capturas;
- `#render` (en tijera y canción) arma el audio en un OfflineAudioContext y lo deja en `window.__wav`.

## Qué hay que construir
1. **`render/record.py` (grabador determinista, sin pantalla real).**
   - Abrir la página en Chromium headless (Playwright) a 1080×1920 y `deviceScaleFactor` 1.
   - Reemplazar el tiempo real por un reloj virtual: avanzar exactamente 1/60 s por cuadro, inyectando un `requestAnimationFrame` y un `performance.now` falsos. Capturar cada cuadro con `canvas.toDataURL` o screenshot y pasarlo a ffmpeg (H.264, `-preset veryfast`, CRF 20, 60 fps).
   - El render puede ir más lento que el tiempo real, pero el video tiene que salir perfecto a 60 fps.
2. **Audio.**
   - Interceptar las llamadas de Web Audio y renderizar la misma secuencia en un `OfflineAudioContext` con el reloj virtual.
   - Alternativa: generalizar el modo `#render` a todas las páginas.
   - Mezclar con ffmpeg y normalizar a -14 LUFS, true peak ≤ -1 dBTP.
3. **`variation/` (que no haya dos videos iguales).** Cada video sale de un genoma:
   - formato;
   - semilla, que va en el hash, por ejemplo `#seed=123`; agregar `seed` a las páginas donde haya `Math.random`;
   - textos (`t1`/`t2`, en inglés, honestos y sin clickbait falso);
   - canción (en la de canción);
   - con o sin música;
   - paleta (si la página lo admite).

   Usar `history.json` y descartar genomas muy parecidos a los últimos 50.
4. **Control de calidad automático antes de subir.** Sacar 6 cuadros y revisar que no estén negros, que no haya bolas fuera de la arena y que el texto no esté cortado. Revisar también el audio: sin clipping y en -14 LUFS. Si algo falla, no se sube.
5. **Subida.**
   - Usar `publish/upload.py`, que ya existe, con `YT_CLIENT_ID`, `YT_CLIENT_SECRET` y `YT_REFRESH_TOKEN`.
   - Generar título, descripción y tags variados con `publish/metadata.py`.
   - Subir 2 videos por día.
   - Si no hay credenciales, dejar los MP4 como artifact del workflow, sin fallar.
6. **`.github/workflows/daily.yml`.**
   - Correr 2 veces por día: genera el genoma, graba, controla y sube.
   - Commitear `history.json`.
   - Cada video tiene que tardar menos de 15 min en un runner.

## Reglas
- No cambiar física, tiempos ni diseño de las páginas aprobadas. Solo se permite agregar: semilla, reloj virtual y modo render.
- Probar primero con un formato (Capas ×2, que no usa azar), mandar 6 cuadros más el MP4 al usuario y recién después hacer los demás.
- Nada de audio ni imágenes de terceros.
