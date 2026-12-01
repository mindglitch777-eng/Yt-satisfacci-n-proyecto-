# "WHEN DID YOU RECOGNIZE THE SONG?" (RACERY, grabación 20261130_001436, ~63 s)

## Mecánica medida
- Bola con gravedad dentro de un círculo blanco. No pierde energía. Cada choque con el borde toca la **nota siguiente de la canción** y el círculo brilla.
- La bola queda atada con **hilos azules** a los últimos ~28 puntos donde chocó, y **crece** en cada choque (de 0,035 R a ~0,11 R).
- Una pastilla rosa **"×2"** da vueltas por el borde a ~135°/s en sentido horario: la bola que la toca se duplica. Primera duplicación cerca de los 41 s (lanzamiento elegido simulando), y como mucho una cada 4 s. Llega a 4 bolas al final.
- Texto: "WHEN DID YOU RECOGNIZE THE SONG?" arriba y "Who Owns This Song?" abajo.

## Nuestra versión
Canciones de dominio público (Für Elise, Grieg, Korobeiniki, Himno a la alegría, Can-can). Final propio: a los 61 s se revela el nombre de la canción y el autor.

## Sonido = recompensa (corrección del usuario 01/12)
Cada choque destapa un pedacito de la canción real, siguiendo desde donde quedó. El pedacito crece con cada choque (0,16 s + 0,03 s por choque, hasta 2,4 s): al principio son notas sueltas y después suena seguida. Es FOMO: querés seguir escuchando. Melodías con su ritmo real. Mezcla a -14 LUFS (render offline con `#render`).

## Ajuste del usuario (01/12): más lento, que el ×2 se note y que la música aparezca al final
Gravedad 1,25 R/s² (la medida). Pastilla ×2 de 0,26 R y sin espera entre duplicaciones: la cantidad crece de forma exponencial (2 a los 9 s, 8 a los 30, 32 a los 42, 64 al final). Cada choque destapa 0,2 s de canción, así que con pocas bolas se oyen notas sueltas y con muchas la canción suena entera. Con muchas bolas se achican y se dibujan menos hilos.
