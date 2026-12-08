# Piezas (paso 6 de SISTEMA.md)

Acá van los módulos que salen de desarmar los 9 formatos aprobados, **sin cambiar su comportamiento**
(test: el módulo y la página original dan los mismos cuadros con la misma semilla).

Cada pieza es un archivo JS que exporta `{tipo, id, init(ctx, genes), step(ctx, dt), draw(ctx, g), events(ctx)}`
y se registra en `index.json`:

```json
{"maquinas": ["prensa"], "arenas": ["caja_chaflanes"], "reglas": ["x2", "x3"], "finales": ["explosion"], "pieles": ["neon"]}
```

Mientras `index.json` esté vacío, el Arquitecto hace **variantes** (genes de página, ganchos y títulos nuevos)
y avisa en su reporte que los **híbridos** (máquina de un formato + arena de otro) esperan este paso.
Desarmar un formato es trabajo de una sesión con Claude Code (≈3 formatos por sesión).
