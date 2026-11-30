# Prensa "15,939 pieces" — medidas del video de referencia (grabación 30/11, e7bb3db3)

Medido con píxeles sobre la grabación (480 px de ancho, caja de 416 px). Todo en fracciones del ancho de la caja (BW).

## Geometría
- Caja: paredes verticales hasta 0.78 BW; chaflanes a 45° hasta el piso a 0.957 BW. Piso de 0.192 a 0.808 BW (0.615 BW de ancho).
- **La placa es del ancho del piso (0.615 BW)**, no de toda la caja. Grosor de choque ≈0.075 BW.
- Reposo: la placa queda a 0.036 BW del techo. Abajo: queda a 0.03 BW del piso.
- Bola inicial: radio 0.0385 BW. Las hijas salen a ×0.9 y nunca bajan de ~0.018 BW (regla del usuario: achicar de a poco, que se vean y que llenen la caja; con ×0.78 a la 4ª aplastada ya eran puntitos).
- ~900 bolas de ese tamaño llenan toda la caja hacia los 35 s; desde ahí el contador sigue la curva medida.

## Tiempo (segundo en que la placa llega abajo)
2.2 · 6.4 · 10.4 · 14.2 · 17.7 · 21.1 · 24.4 · 27.5 · 30.5 · 33.4 · 36.2 · 38.6 · 41.2 · 43.1 · 44.3 → explota a 45.2.
Ciclo: baja en 0.33P, queda abajo 0.1P, sube en 0.38P y espera arriba el resto (P = tiempo hasta el golpe siguiente).

## Contador
1 → 3 (10.4 s) → 9 → 21 → 49 → ~110 → ~240 → ~408 → ~850 → ~1.760 → ~3.130 → ~5.450 → ~8.840 → ~13.645 → 15.939.
Solo se parte lo que queda DEBAJO de la placa (cada una = 3).

## Física (regla permanente del usuario)
- La bola rebota libre por toda la caja con gravedad. Nunca se la empuja ni se escurre. Los 2 golpes errados salen de su trayectoria natural.
- La placa es sólida: nada la atraviesa. Las bolas llenan toda la caja y al final explota.

Implementación de referencia: `prensa_x3.html` (artifact "Prensa x3"). `#t=20` en la URL adelanta la simulación para revisar cuadros.
