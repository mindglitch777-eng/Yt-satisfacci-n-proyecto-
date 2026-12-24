# Recreaciones de 4 virales (23/12/2026) — fuera de la fábrica

Recreaciones por código de los 4 virales que eligió el usuario, comparadas contra sus grabaciones
(cuadros + sonido) en 3-4 vueltas. **Nada de esto está en la fábrica** hasta que el usuario lo apruebe
en la página de comparación.

| Archivo | Mecánica |
|---|---|
| `f1_liquidos.py` | 5 líquidos, uno se rompe, esperamos 8 años (gota de brea). Reloj con los tiempos medidos del original. |
| `f2_engranajes.py` | 15 engranajes ÷5: el arcoíris tarda 193,5 años en dar una vuelta. |
| `f3_fusion.py` | Fusión de fichas en un círculo arcoíris; forma final programada (búsqueda de semilla) al seg ~54. Emblemas propios, sin logos. Gen `tema`: emblemas, futbol, paises, famosos (`nichos.py`): `python3 f3_fusion.py out/x.mp4 futbol`. |
| `f4_formulas.py` | Carrera n², n³, 2ⁿ, n!, nⁿ hasta 1.000 y después 1.000.000. |

- `lib.py`: lienzo 1080x1920 (PIL), brillo, cámara y sintetizador suave (senos, campanitas, golpes graves; sin ruido).
- `cmp.py N video.mp4 t1 t2 ...`: hoja original/recreación + diferencia por cuadro + golpes de sonido coincidentes.
- Uso: `cd recreaciones && python3 f1_liquidos.py out/f1.mp4` (solo numpy + Pillow + ffmpeg).

Pendiente para pasar a la fábrica (solo con el sí del usuario): portarlos a páginas HTML del grabador
(`render/recorder.mjs`) y declarar 3+ genes reales en `genes_pagina` (ya hay ganchos en `GEN` de cada archivo:
set de líquidos, relación/cantidad/paleta de engranajes, tema de fichas/melodía, fórmulas/metas/escala).
