# "WHICH ONE CAN REACH THE CENTER?" (grabación 20261130_002404, ~85 s)

## Mecánica
- Disco de anillos concéntricos hechos de ladrillitos, con una calavera en el centro.
- Arriba, una barra con 6 concursantes (PHONE 15 cm, CRAYON 9 cm, ERASER 5 cm, COIN 2,4 cm, PAPER CLIP 3 cm, GLITTER 0,2 mm). El que juega tiene un círculo blanco; el que se trabó, una X roja.
- El objeto da vueltas pegado al borde exterior (una vuelta cada ~2,75 s) y en cada vuelta se come un grosor de capa, en espiral. Los pedacitos salen volando hacia afuera.
- La cámara se acerca para que la órbita se vea siempre del mismo tamaño. El color del borde que se come cambia por etapa (rojo → naranja → amarillo → verde → celeste → azul → violeta → rosa) y hacia el centro avanza la gama.
- Cuanto más grande el objeto, antes se traba y sale el siguiente desde donde quedó.

## Turnos medidos
teléfono 0–4 s · crayón 4–26 · goma 26–38 · moneda 38–47 · clip 47–68 · brillantina 68–84 (llega al centro).

## Implementación
Anillos geométricos (cada uno 2,5% más chico), así se ven igual a cualquier zoom. Los anillos enteros se dibujan en una imagen guardada (60 fps); solo los que se están comiendo se dibujan en vivo. Lleva el mismo phonk propio.

## Versión propia (pedido del usuario 30/11)
- Concursantes: leyendas históricas de dominio público (Lincoln, Napoleón, Beethoven, Da Vinci, Newton, Cleopatra), con retratos propios dibujados por código. No se usan fotos ni imágenes de terceros. Título: "WHICH LEGEND CAN REACH THE CENTER?".
- Anillos visibles uno por uno: cada anillo tiene su separación oscura, ladrillos alternados como una pared y una línea blanca cada 5 anillos.
- La ficha rueda pegada al borde que se come y se ve siempre grande (≥10% del ancho).

## Mecánica de cada turno (revisada cuadro a cuadro, corrección del usuario 30/11)
1. La ficha **entra lanzada desde afuera** (arriba a la derecha) y cae en el escalón que dejó la anterior, a las 3 (0,8 s). La primera ya arranca cavando (gancho del primer cuadro).
2. Da vueltas **en sentido horario** pegada al borde y se come una capa entera por vuelta (todo lo que está del borde hacia afuera en ese ángulo cae en pedacitos): queda un surco limpio en espiral.
3. Frena (último segundo) y queda **trabada ~1 s**.
4. Aparece la X roja; la cámara **se mete hacia el disco** (zoom fuerte que vuelve) y **gira** para dejar el escalón a las 3; cambia el color y se lanza la siguiente.
Turnos: 0–5,2 · 5,2–26 · 26–38 · 38–47 · 47–68 · 68–84 s.
