# Formatos virales recreados (Python)

Recreaciones por código de 4 virales que grabó el usuario (23/12/2026), comparadas cuadro por cuadro y por sonido
contra las grabaciones y aprobadas por él el 24/12 ("Pasar los 4"). Capturas de referencia: `reference/virales/grab_*.jpg`.

| Formato (catálogo) | Archivo | Genes de página (anti-repetición) |
|---|---|---|
| `liquidos_8anios` | `f1_liquidos.py` | paleta, fondo, orden (normal/espejo), martillo |
| `engranajes_anios` | `f2_engranajes.py` | rel (4/5/6 por engranaje: cambia cuentas y años), paleta, final (arcoíris/dorado) |
| `fusion_nichos` | `f3_fusion.py` + `nichos.py` | tema (emblemas/fútbol/países/famosos), melodía (dominio público), borde |
| `formulas_carrera` | `f4_formulas.py` | paleta, meta1 (100/1.000/10.000), fórmulas (clásico/alt con 3ⁿ) |

- Los graba `render/record.py` igual que a las páginas HTML: cuando `html` del catálogo es un `.py`, en vez del grabador JS
  corre `correr.py` (mismo contrato: video sin audio, audio f32 crudo, eventos hud/evento/final). Master, cámara y QC son los de siempre.
- `correr.py` graba en paralelo por tramos (un proceso por núcleo). En 4 núcleos: 35 s a 2,5 min por video a 60 fps.
- La fusión dura 32 s (el original, 57 s; la regla D de la fábrica pide 14–33 s). La forma final se programa con una
  búsqueda previa de semilla y ritmo de caída (simulación determinista) para que llegue entre los seg 27 y 31.
- Sin logos, escudos, caras ni nombres reales; melodías de dominio público; sonidos hechos por código (senos y campanitas, sin ruido).
- Prueba suelta: `cd formats/virales && python3 f3_fusion.py /tmp/x.mp4 futbol` (vista previa a 540x960).
