# Carrera por pisos "1,000,000 VS 100 VS 1 — who reaches the bottom first?" (grabación 20261130_001921, BONG)

Medido con OCR cuadro a cuadro (el video arranca en el segundo 15,5 de la grabación).

## Reglas
- 3 columnas, 12 pisos cada una. Vida del piso k = 30·4^(k-1): 30, 120, 480, 1.920… 125.829.120. Cada golpe de una bola en el piso le saca 1.
- Columna 1: 1.000.000 bolas "NEVER CHANGES". Columna 2: 100 bolas ×3 por piso. Columna 3: 1 bola ×8 por piso.
- Sin gravedad: las bolas van a velocidad constante. La bola sola rebota lento (~1,5 golpes/s) en el hueco del piso 1.
- Texto: título, "WHO REACHES THE BOTTOM FIRST?", "LEADER" sobre la columna que va más abajo, cuenta, "FLOOR k/12", multiplicador en el color de la columna y "Pick a side in the comments" abajo.

## Segundos en que cada columna llega al piso k
- 1M: 2→0,3 · 8→1 · 9→2 · 10→6 · 11→24, y queda trabada en el 11.
- 100: 3→1 · 4→2 · 5→3 · 6→4 · 7→6 · 8→9 · 9→14 · 10→21 · 11→30 · 12→43, y queda trabada en el 12 (llega a 78%).
- 1: 2→20 · 3→36 · 4→45 · 5→50 · 6→56 · 7→58 · 8→61 · 9-12→62-63,5. Gana a los ~64: "1 BALL WINS! 100 balls were 78% through the last floor!". Cuenta final 8^11 = 8.589.934.592.
- "SLOW MOTION" con fondo rojizo desde el segundo ~47.

## Implementación
Bolas reales a velocidad constante (hasta 150 por columna) y un relleno de puntitos según la cuenta. La bola sola saca 1 por golpe; su lanzamiento se elige simulando para que el golpe 30 caiga a los 20 s. Con muchas bolas, la vida baja siguiendo los segundos medidos.
Variante de 2 columnas (grabación 0020, "1 ball vs 10,000 balls", 16 pisos, ×3 vs ×12): misma página, se cambian COLS y FLOORS.

## Regla del usuario (30/11): la resta tiene que verse
- Nada de puntos quietos: cada bola real arrastra un grupito de puntos y todo se mueve, sube y baja.
- La vida del piso baja solo cuando una bola choca contra la plataforma (chispa en el punto de choque), a un ritmo parejo por golpe.
- El piso se rompe con el golpe que lo deja en 0, nunca por tiempo.
