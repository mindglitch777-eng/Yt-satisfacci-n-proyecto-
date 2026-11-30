# Bola esquiva "THIS GREEN BALL IS MESSI PRIME" (PhysicsPlayground, grabación 20261130_001332, loop de ~45,5 s)

Medido con el ángulo y la separación de las varillas y siguiendo la bola verde cuadro a cuadro (fracciones del radio R).

## Máquina
Dos piezas doradas en L, cada una girada 180° respecto de la otra. Cada pieza es una varilla de ~1,32 R que termina en el borde del círculo, más un brazo de 0,31 R en su punta interior. Juntas forman una caja de 0,52 × 0,31 R.

Ciclo de **2,333 s** exactos (aplasta a 0,7 + k·2,333 s), contado desde el aplaste anterior:
- 0–0,25 s: vuelve a ser caja.
- 0,25–0,55 s: se separa (las varillas quedan a ~0,94 R).
- 0,55–1,05 s: gira abierta.
- 1,05–1,35 s: se cierra.
- 1,35–2,08 s: caja quieta que gira despacio (+20°).
- 2,08–2,33 s: se aplasta, acelerando (paralelogramo que se achata).

Cada vuelta queda 45° más girada.

## Bola verde
Va sin gravedad, siempre a **2,14 R/s**. Esquiva 10 aplastadas por su propia trayectoria (lanzamiento elegido simulando). En la 11ª (24 s) la caja, mientras se cierra, va a buscarla, la encierra y la aplasta: explota en 6 bolas (rojo, rosa, amarillo, naranja).

## Después
Cada bola aplastada explota en 10. Cantidad medida: 24 s: 6 · 28: 15 · 30: 25 · 32: 50 · 34: 90 · 36: 180 · 38: 350 · 40: 600 · 42: ~900, círculo lleno. A los 45,5 s destello blanco y vuelve al principio (loop).

## Visual
Fondo bordó oscuro, aro rojo neón con brillo, varillas doradas con bisagras, texto blanco condensado en 2 líneas debajo del círculo. Música: el mismo phonk propio (4 tiempos por vuelta).

## Corrección del usuario (30/11): movimientos más lógicos, la bola no se queda quieta, 60 fps
- Giro continuo: sin saltos entre fases (smootherstep).
- Las varillas terminan un poco antes del borde, así la bola no queda trabada en la esquina. Si una bola casi no avanza en 0,4 s, sale hacia el centro (determinista, para que la búsqueda siga valiendo). Las varillas siempre cubren el largo de la caja.
- La aplastada cuenta el grosor de la varilla: no se escapa en el último instante.
- 60 fps: fondo y aro con brillo pre-dibujados una sola vez y brillo de la verde horneado en su sprite (nada de shadowBlur por cuadro). Física a 120 Hz, ~0,45 ms por paso con 700 bolas.
- Si va atrasado contra la curva medida, el estallido es más grande (6 a 30 bolas). Así el ritmo no depende de la suerte.
