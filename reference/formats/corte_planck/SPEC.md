# corte_planck — "Cortar a la mitad hasta la longitud de Planck"

## Referencias
Neon Bounce HQ (radar 2026-W50). Capturas en esta carpeta:
| video | vistas | outlier |
|---|---|---|
| KjDnfJ_6ILE Watermelon | 12,98 M | 201,6× |
| f-OCjtMLCRo Strawberry | 10,44 M | 162,3× |
| MGvJ_gXrHpg Steak | 1,76 M | 27,4× |
| i2B7S6WqsnU Moon | 1,47 M | 22,8× |
| rLLTdTDrtV0 Universe | 0,71 M | 11,0× |

Videos completos: no se pudieron bajar desde el container (googlevideo bloqueado). `.github/workflows/referencias.yml`
los baja desde Actions; cuando estén en `reference/videos/raw/`, medir con `tools.refstudy` y ajustar ritmo y textos.

## Mecánica (de las capturas)
- Pantalla completa (sin arena): el objeto grande al centro, una hoja que lo corta a la mitad.
- Arriba: título en 2 líneas ("CUTTING A STEAK 🥩" / "UNTIL THE PLANCK LENGTH" abajo en las capturas de portada).
- Durante el video: contador grande de cortes arriba ("78 CUTS") y abajo el nombre de lo que se ve + el tamaño
  ("SUGAR MOLECULES" / "596 pm" / "SIZE").
- Cada corte reduce el tamaño a la mitad; la cámara entra en la mitad que queda. Las etapas cambian con la escala:
  objeto → células → moléculas → átomos → … → Planck.

## Nuestra versión (2D, dibujada en código)
- Ventana = pantalla completa. Textura infinita: rejilla con hash por capa (celda 2^-j) y rebase en cada corte
  (zoom ×2 hacia la mitad que contiene el centro del objeto), así la textura es continua.
- Cortes alternados vertical/horizontal. Los primeros (lentos) se ven enteros: la hoja entra (38 %), la otra mitad se
  aleja y cae, la cámara entra (62 %). Desde ~6 cortes/s solo destello de la línea de corte.
- Pacer (`ritmo`): parejo o explosivo; el último tramo es exponencial (decenas de cortes por segundo) hasta Planck a los 24,4 s.
- Etapas por tamaño real: material del objeto (≥1,5 mm) · células/fibras/cristales · moléculas · átomos · espacio vacío ·
  núcleo · quarks · espuma cuántica. Campanita en cada cambio de etapa.
- Final: silencio 0,3 s → golpe grave + acorde, cartel "PLANCK LENGTH / 1.6 × 10⁻³⁵ m", colchón suave y loop al objeto entero (27,6 s).
- Sonido suave (regla 15/12): golpe sordo de la hoja + nota pentatónica que sube; tono continuo cuando hay >14 cortes/s. Sin ruido.

## Genes de página (regla de variación)
objeto (6, con Tung Tung Sahur como ficha brainrot) × paleta (5) × herramienta (cuchillo/láser/tijera) × ritmo (2) = 180 combinaciones.
