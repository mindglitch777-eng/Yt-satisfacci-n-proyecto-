// Genes de variación comunes (anti-repetición): paletas y perillas numéricas que cada página lee de window.__GENOME.
// Regla (15/12/2026): todo formato declara en sistema/catalogo.json → genes_pagina al menos 3 ejes reales
// (color + cantidad + algo de la lógica: tamaño de bolitas, ritmo, giro, piezas…) y la página los usa.
window.VAR = (() => {
  const PALETAS = {
    pastel:    ['#ffadad', '#ffd6a5', '#fdffb6', '#caffbf', '#9bf6ff', '#a0c4ff', '#bdb2ff', '#ffc6ff'],
    neon:      ['#ff2bd6', '#00f5ff', '#39ff14', '#fff01f', '#ff5e00', '#9d4bff'],
    fuego:     ['#ff3b30', '#ff6a00', '#ff9f0a', '#ffd60a', '#ff375f', '#ffb347'],
    oceano:    ['#00b4d8', '#48cae4', '#3a86ff', '#90e0ef', '#2ec4b6', '#4361ee', '#80ffdb'],
    caramelo:  ['#ff5d8f', '#ff97b7', '#ffd166', '#06d6a0', '#118ab2', '#ef476f', '#f78c6b'],
    bosque:    ['#40916c', '#52b788', '#95d5b2', '#d8f3dc', '#b7e4c7', '#74c69d', '#e9c46a'],
    atardecer: ['#f72585', '#b5179e', '#7209b7', '#f77f00', '#fcbf49', '#ff6b6b'],
    hielo:     ['#e0fbfc', '#98c1d9', '#7bdff2', '#b2f7ef', '#cdb4db', '#a2d2ff'],
  };
  const num = (v, def, min, max) => { const x = parseFloat(v); return isFinite(x) ? Math.max(min, Math.min(max, x)) : def; };
  // reparte una paleta en n tonos (para degradés: pisos, anillos…), repitiendo en orden
  const reparto = (pal, n) => Array.from({ length: n }, (_, i) => pal[Math.round(i * (pal.length - 1) / Math.max(1, n - 1))]);
  return { PALETAS, paleta: (n, def) => PALETAS[n] || def, num, reparto };
})();
