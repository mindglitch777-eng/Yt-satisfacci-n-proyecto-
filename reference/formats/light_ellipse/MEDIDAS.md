# Elipse de luz (upperclass, grabación 20261130_001548, ~31 s)

## Geometría medida
Elipse vertical, alto/ancho = 1,94 (semiejes 1 y 1,94). Focos marcados con circulitos grises en (0, ±1,66). Borde con degradé arcoíris y brillo.

## Mecánica
- Un rayo de luz sale del foco de abajo. Por la propiedad de la elipse, todo rayo que pasa por un foco rebota hacia el otro foco.
- Cada vez que un rayo cruza un foco **se divide en 2** y se abre en abanico. Como nacen en el foco, los hijos también pasan por los focos: los frentes quedan sincronizados (se ven las "copas" de luz).
- Color según la dirección: los abanicos quedan ordenados como un arcoíris.
- Hasta los 26 s se siguen abriendo (tope de 420 rayos). Después la elipse los junta solos sobre el eje mayor y termina en una línea brillante (final a los 31 s).

## Render
Los rayos se pintan en una capa de luz que se va apagando (estela) y el borde se dibuja una sola vez: 60 fps en la prueba. Al dividirse suena una campanita pentatónica que sube, más el phonk propio.

## Corrección del usuario (01/12): más lento, más satisfactorio, círculo más chico
Medido a 6 fps: los rayos son haces largos (estela de ~1 s) que van a ~1,76 semiejes/s (de arriba abajo en ~2,2 s); se dividen en cada pasada por un foco (1 → 2 a 0,8 s → 4 a 3,1 s → 8 a 5,1 s). La elipse ocupa ~2/3 del alto de la pantalla. El destello y los circulitos de los focos son chicos.
