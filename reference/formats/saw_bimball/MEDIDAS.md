# Sierra ×2 (Bimball, grabación 20261130_001714, 1 → 1.280 bolas, ~66 s)

Medido con el ángulo de la cuchilla cuadro a cuadro y OCR del contador. Todo en fracciones del radio R del círculo.

## Geometría
- Eje (bola gris) abajo del centro a 0,855 R, de radio 0,17 R. Dos rampas dentadas fijas salen del eje a ±53° de la vertical hasta el borde.
- Cuchilla dentada en forma de cuña: gira desde el eje, mide 0,9 R de largo y ±15° de ancho. Golpea contra cada rampa (centro a ±38°).
- Bolas de radio 0,041 R, canicas de vidrio (carmesí, crema, dorado, durazno). No se achican.
- **Sin gravedad** (medido siguiendo la bola: va en línea recta a velocidad constante ~1,55 R/s y rebota). Las bolas chocan entre sí; al final se apilan en masa.

## Ritmo
- Golpea cada **1,552 s** (constante), alternando lados. El primero es a la derecha a los 1,5 s. Cruza en 0,45 s acelerando y el resto del tiempo queda quieta contra la rampa.
- Lo que queda atrapado entre la cuchilla y la rampa se parte en 2 (+1). La cuchilla en movimiento golpea a las bolas y las tira para arriba.
- Primer corte en el 3er golpe (4,6 s). Final a los ~65,4 s: el círculo se abre y caen todas.

## Contador por golpe
1,1,2,3,3,3,3,4,5,5,5,5,7,7,8,9,9,11,15,16,18,21,25,33,40,49,61,78,100,130,172,223,283,341,411,491,571,676,787,938,1.080,1.280

## Implementación
La bola sola se lanza (elegido por simulación) para salvarse en los golpes 1 y 2 y caer en el 3. Desde el golpe 13 el contador sigue la curva medida: si la física se adelanta no corta de más, y si se atrasa nacen bolas en la punta de la cuchilla. Tope de 800 bolas reales.

## Diseño (corrección del usuario 30/11: "se ve pobre")
- Metal cepillado gris con vetas claras, borde oscuro fino. Dientes GRANDES en escalón (11 por rampa, alto 0,065 R) y remaches blancos grandes en fila bajo los dientes.
- Cuchilla con dientes en los dos bordes (8 por lado), veta clara central. Eje: esfera metálica con grietas oscuras.
- Al cortar: la bola se deshace en pedacitos de su color que quedan flotando, y las 2 nuevas salen por la boca del corte hacia el centro. Las que agrega la curva salen en chorro, nunca todas juntas.
- Contador "N BALLS" en letra redondeada gruesa (Lilita One) con borde negro.

## Regla del usuario (30/11): ninguna bola sale de la nada
- Cada bola nueva nace de un corte (×2). Nada de chorros de relleno ni bolas que quedan apretadas o rotas abajo.
- Los pedacitos del corte duran menos de 1 s y se desvanecen.
- El ritmo se ajusta sin inventar bolas: solo cambia cuánto tarda una bola golpeada en volver a su velocidad (si va atrasada caen más en la sierra; si va adelantada vuelan más).
