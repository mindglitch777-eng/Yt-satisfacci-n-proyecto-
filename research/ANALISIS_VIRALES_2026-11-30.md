# Análisis de videos virales del nicho (30/11/2026)

Fuentes:
- 13 grabaciones de pantalla del usuario (TikTok): videos virales + perfiles.
- Respuesta de la IA de YouTube Studio: 86 Shorts outliers del nicho (2x a +50x la media de su canal).
- Datos de Apify: 261 videos de TikTok de los últimos 3 meses, 130 canales.

## Qué hace cada viral (lo que se ve en las grabaciones)
| Canal | Qué es | Enganche del segundo 0–1 | Sonido | Final |
|---|---|---|---|---|
| mindconnect21 (11,5M, 24 videos) | bola en una caja que rompe capas de líneas; el contador se duplica 1→2→4…→1024; la caja se agranda | contador "1" y la bola ya rompiendo; primer ×2 a los 0,3 s, después ~1 por segundo | tono por golpe, cada vez más agudo | 1024 con zoom out |
| Simula Lab (simula_forge) | bola en una línea giratoria que se come una bandera de EE.UU. hecha de miles de franjas | la imagen ya está armada y empieza a romperse | audio meme hablado ("I took the governor…") | la bandera desaparece |
| PhysicsPlayground | brackets que giran dentro de un aro rojo y una bola verde que se multiplica hasta llenar | texto fijo "THIS GREEN BALL IS MESSI PRIME" (meme de identidad) | canción de moda (Doja) | lleno de bolas rosas |
| RACERY | bolas con carita que rebotan y dejan líneas tipo string art; cada choque toca una nota | "WHEN DID YOU RECOGNIZE THE SONG?" + "Who Owns This Song?" | la melodía de una canción conocida, nota por nota | se arma la canción y el dibujo |
| upperclass251 | aro ovalado; la bola deja rayos de luz arcoíris que se acumulan en degradados | luz y color desde el frame 1 | canción en español (tendencia) | figura de luz completa |
| La choco patate | 1000 anillos finos, contador que BAJA 1000→0 | número grande en el centro | — | 0 |
| Bimball (3 videos, 2,7M) | dos conos dentados que parten la bola; "¿Se va a desbordar?" | "1 BALLS" + la máquina ya moviéndose | golpes | 1.280 bolas que DESBORDAN el círculo |
| BONG | carrera en columnas "1.000.000 vs 100 vs 1" / "1 ball vs 10.000"; ×3 vs ×12 por piso | dos o tres equipos con número y regla visibles | ticks | cámara lenta en la llegada; "pick a side" |
| BongoBeats | 2 agujas en un círculo; olas de color | "Wait for the drop" | **phonk** (el drop sincronizado) | explosión en el drop |
| Ballistic Lab (YouTube 593k con 1.300 subs) | objetos (celular, crayón, moneda, clip…) disparados a una espiral con calavera en el centro | "WHICH ONE CAN REACH THE CENTER?" + fila de candidatos | golpes | se eliminan uno por uno; gana uno |

Perfiles: BONG repite UNA plantilla (columnas) con variaciones: identidad de serie. NexusBoxLab prueba muchas máquinas distintas: le pegan pocas.

## Patrones que se repiten
1. **La pregunta o el meme en pantalla es el gancho, no la física.** "Messi prime", "¿reconociste la canción?", "¿cuál llega al centro?", "¿se desborda?", "1 vs 10.000". Siempre invita a comentar o a elegir.
2. **El audio manda.** Canción de moda, phonk con drop, melodía conocida nota por nota o audio meme. Casi nunca son golpes solos.
3. **Un número que se mueve hacia una meta clara:** 1→1024, 1000→0, 1→1.280 y desborde, ×3 vs ×12.
4. **Algo ya pasa en el segundo 0** y el primer evento (×2, golpe o rotura) llega antes del segundo 1.
5. **Transformación visual continua:** se arma o se rompe una imagen (bandera, string art, luz) o se llena hasta desbordar. Coincide con la IA de YouTube: "ningún viral mantiene un bucle estático".
6. **Elegir bando:** columnas, objetos o colores. Genera comentarios.
7. **Duración:** 20–60 s. La IA de YouTube dice que los picos están entre 20 y 30 s.

## Lo que agrega la IA de YouTube Studio (86 outliers)
- "0% vs 100%" (softness/rigidez) en 3D: 37,8M, 16,4M y 13,9M (outliers de 25x a 100x).
- Escape y multiplicación con número: "Will a ball escape?" 36,7M; "It crushed one ball into 15,939 pieces 💀" 3,3M (76,8x); "Every ball crushed splits into 3 🔨" 1,9M.
  → El crusher SÍ funciona en YouTube cuando el título tiene un número concreto y un resultado.
- Música por colisión: "These Bounces Play a Famous Song. Can You Name It? 🎵" 869k (21x).
