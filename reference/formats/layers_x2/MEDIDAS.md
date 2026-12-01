# Capas ×2 "1 → 1024" (grabación 20261130_001140, loop de 29,8 s)

Medido con OCR del contador a 10 fps y cuadros de la caja.

## Mecánica
- Caja con techo. Abajo, una pila de muchas capas finitas (líneas). Una bola con brillo y estela cae, golpea la pila y rebota hasta el techo.
- Cada golpe **corta el doble de capas que el anterior** (1, 2, 4… 512). El contador muestra el total: 2, 4, 8… 1024.
- Las capas cortadas se parten donde pegó la bola y quedan colgando de las paredes como cuerdas (forman la "V").
- La pila baja, así que cada caída es más larga (los intervalos crecen como √profundidad, con gravedad constante; hueco inicial ≈ 12 capas). La cámara se aleja hasta un límite y después sigue a la bola.
- La bola cambia de color en cada golpe. La pila también cambia de color: celeste → azul → violeta → salmón → rosa.

## Golpes medidos (s)
0,3 · 1,3 · 2,5 · 3,8 · 5,2 · 7,0 · 9,6 · 13,0 · 17,6 · 24,2. Vuelve a empezar a los 29,8 (loop).
La trayectoria es una parábola exacta entre golpes, que toca el techo y cae en esos segundos.

## Mecánica correcta (corrección del usuario 01/12, medida a 15 fps)
- No es un solo toque que rompe todo. La bola cae, toca la pila y la **va perforando hacia abajo capa por capa**: cada capa se rompe cuando la bola la cruza.
- Pasada k: perfora 2^(k-1) capas. Duración medida: 64 capas ≈ 0,5 s; 512 ≈ 1,4 s (≈ 0,06·√N).
- Al terminar **rebota hasta el techo** (el contador sube en ese momento) y en la bajada siguiente vuelve a perforar el doble.
- Las mitades de cada capa rota **saltan hacia arriba** bisagradas en las paredes y después caen colgando (abanico).
- Cada capa tiene su color según la profundidad: celeste → azul → violeta → rosa → rojo → amarillo → verde.
- La cámara sigue a la bola con el ancho de la caja fijo (~74% de la pantalla).

## Final propio (pedido del usuario 01/12: que dure más o tenga final)
Una pasada más con la misma ley de tiempos (2048 capas, golpe a los 33,2 s, perforación 2,1 s) → explosión + cartel "2048 LAYERS DESTROYED!" → loop a los 40 s.
