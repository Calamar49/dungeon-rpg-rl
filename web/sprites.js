/* Arte dibujado por codigo en <canvas> 2D, traduccion directa de sprites.py (que lo dibujaba con
 * figuras de Matplotlib). El espacio de datos es un cuadrado de 10x10 con Y hacia arriba, igual que
 * `ax.set_xlim(0,10); ax.set_ylim(0,10)` en Python; T.x()/T.y() convierten a pixeles de canvas (Y abajo). */
"use strict";

const PALETAS = {
  heroe:    { piel: "#f0c9a0", ropa: "#2b5fa5", ropa2: "#1d3f73", metal: "#c7cdd4", detalle: "#d4af37" },
  rival:    { piel: "#e8b48a", ropa: "#8a1f2b", ropa2: "#5c1319", metal: "#d8c0a0", detalle: "#dedede" },
  slime:    { cuerpo: "#4fd67a", cuerpo2: "#2fa858", ojo: "#143d1f" },
  goblin:   { piel: "#7fae4e", ropa: "#6b4423", ropa2: "#4a2e17", detalle: "#c0392b" },
  esqueleto:{ hueso: "#eef0e6", hueso2: "#cfd2c2", detalle: "#5a5a5a" },
  orco:     { piel: "#5c7a4a", ropa: "#5a3a22", ropa2: "#3d2715", detalle: "#8b0000" },
  wraith:   { cuerpo: "#8a7ab5", cuerpo2: "#4e3f72", ojo: "#e0e0ff" },
  dragon:   { piel: "#8b1e1e", piel2: "#5e1212", ala: "#3a0d0d", detalle: "#ffcf40" },
};

class Lienzo {
  constructor(g, scale) { this.g = g; this.s = scale; this.lw = Math.max(1, scale * 0.012); }
  X(x) { return x * this.s; }
  Y(y) { return 10 * this.s - y * this.s; }
  _trazo(color) { if (color) { this.g.strokeStyle = color; this.g.lineWidth = this.lw; this.g.stroke(); } }
  rect(x, y, w, h, color, borde = "black") {           // (x,y) = esquina inferior-izquierda, w/h hacia arriba (convencion matplotlib)
    const g = this.g;
    g.beginPath(); g.rect(this.X(x), this.Y(y + h), w * this.s, h * this.s);
    g.fillStyle = color; g.fill(); this._trazo(borde);
  }
  circ(cx, cy, r, color, borde = "black") {
    const g = this.g;
    g.beginPath(); g.arc(this.X(cx), this.Y(cy), r * this.s, 0, Math.PI * 2);
    g.fillStyle = color; g.fill(); this._trazo(borde);
  }
  elipse(cx, cy, anchoTotal, altoTotal, color, borde = "black") {
    const g = this.g;
    g.beginPath(); g.ellipse(this.X(cx), this.Y(cy), (anchoTotal / 2) * this.s, (altoTotal / 2) * this.s, 0, 0, Math.PI * 2);
    g.fillStyle = color; g.fill(); this._trazo(borde);
  }
  poligonoDatos(puntos, color, borde = "black") {        // puntos: [[x,y], ...] en espacio de datos (0..10)
    const g = this.g;
    g.beginPath();
    puntos.forEach(([x, y], i) => { const px = this.X(x), py = this.Y(y); i === 0 ? g.moveTo(px, py) : g.lineTo(px, py); });
    g.closePath(); g.fillStyle = color; g.fill(); this._trazo(borde);
  }
  cuna(cx, cy, r, theta1Deg, theta2Deg, color, borde = "black") {   // equivalente a mpatches.Wedge (pie solido)
    const n = 20, pts = [[cx, cy]];
    for (let i = 0; i <= n; i++) {
      const t = (theta1Deg + (theta2Deg - theta1Deg) * (i / n)) * Math.PI / 180;
      pts.push([cx + r * Math.cos(t), cy + r * Math.sin(t)]);
    }
    this.poligonoDatos(pts, color, borde);
  }
  poligonoRegular(cx, cy, r, nLados, color, borde) {
    const pts = [];
    for (let k = 0; k < nLados; k++) { const a = Math.PI / 2 + k * (2 * Math.PI / nLados); pts.push([cx + r * Math.cos(a), cy + r * Math.sin(a)]); }
    this.poligonoDatos(pts, color, borde);
  }
}

/* ---------------------------------------------------------------- heroe (y rival del duelo, con otra paleta) */
function dibujarHeroe(L, x, y, { escala = 1.0, bob = 0.0, atacando = 0.0, flip = false, paleta = "heroe" } = {}) {
  const s = escala, dx = 0.35 * atacando * (flip ? -1 : 1), px = x + dx, py = y + bob, pal = PALETAS[paleta];
  L.rect(px - 0.18 * s, py - 0.55 * s, 0.14 * s, 0.35 * s, pal.ropa2);
  L.rect(px + 0.04 * s, py - 0.55 * s, 0.14 * s, 0.35 * s, pal.ropa2);
  L.rect(px - 0.22 * s, py - 0.25 * s, 0.44 * s, 0.4 * s, pal.ropa);
  L.rect(px - 0.22 * s, py - 0.25 * s, 0.44 * s, 0.1 * s, pal.detalle);
  L.circ(px, py + 0.28 * s, 0.17 * s, pal.piel);
  L.cuna(px, py + 0.28 * s, 0.19 * s, 20, 160, pal.metal);
  const lado = flip ? -1 : 1;
  L.rect(px - lado * 0.33 * s, py - 0.1 * s, 0.1 * s, 0.28 * s, pal.metal);
  const largo = 0.3 * s + 0.25 * s * atacando, ex = px + lado * (0.3 * s);
  L.rect(lado > 0 ? ex : ex - largo, py, largo, 0.055 * s, pal.metal);
}

/* ---------------------------------------------------------------- monstruos humanoides (goblin, orco) */
function monstruoHumanoide(L, x, y, { escala, bob, atacando, flip, pal, pielK = "piel", ropaK = "ropa", cabezaExtra = null }) {
  const s = escala, dx = 0.3 * atacando * (flip ? 1 : -1), px = x + dx, py = y + bob;
  const colRopa = pal[ropaK] || pal.ropa2 || "#333";
  L.rect(px - 0.16 * s, py - 0.5 * s, 0.13 * s, 0.3 * s, colRopa);
  L.rect(px + 0.03 * s, py - 0.5 * s, 0.13 * s, 0.3 * s, colRopa);
  L.rect(px - 0.2 * s, py - 0.22 * s, 0.4 * s, 0.34 * s, pal[ropaK] || "#555");
  L.circ(px, py + 0.25 * s, 0.18 * s, pal[pielK] || pal.cuerpo || "#8a8");
  const lado = flip ? -1 : 1, colOjo = pal.detalle || pal.ojo || "red";
  L.circ(px + lado * 0.07 * s, py + 0.27 * s, 0.035 * s, colOjo);
  L.circ(px - lado * 0.07 * s, py + 0.27 * s, 0.035 * s, colOjo);
  if (cabezaExtra) cabezaExtra(L, px, py, s, lado);
}

function dibujarGoblin(L, x, y, o = {}) {
  const pal = PALETAS.goblin;
  monstruoHumanoide(L, x, y, { escala: o.escala ?? 0.85, bob: o.bob ?? 0, atacando: o.atacando ?? 0, flip: o.flip ?? true, pal,
    cabezaExtra: (L, px, py, s) => {
      L.poligonoDatos([[px - 0.2 * s, py + 0.3 * s], [px - 0.33 * s, py + 0.42 * s], [px - 0.16 * s, py + 0.35 * s]], pal.piel);
      L.poligonoDatos([[px + 0.2 * s, py + 0.3 * s], [px + 0.33 * s, py + 0.42 * s], [px + 0.16 * s, py + 0.35 * s]], pal.piel);
    } });
}

function dibujarOrco(L, x, y, o = {}) {
  const pal = PALETAS.orco;
  monstruoHumanoide(L, x, y, { escala: o.escala ?? 1.1, bob: o.bob ?? 0, atacando: o.atacando ?? 0, flip: o.flip ?? true, pal,
    cabezaExtra: (L, px, py, s) => {
      L.poligonoDatos([[px - 0.05 * s, py + 0.14 * s], [px - 0.08 * s, py + 0.06 * s], [px - 0.02 * s, py + 0.12 * s]], "white");
      L.poligonoDatos([[px + 0.05 * s, py + 0.14 * s], [px + 0.08 * s, py + 0.06 * s], [px + 0.02 * s, py + 0.12 * s]], "white");
    } });
}

function dibujarEsqueleto(L, x, y, o = {}) {
  const pal = PALETAS.esqueleto, s = o.escala ?? 0.9, flip = o.flip ?? true;
  const dx = 0.3 * (o.atacando ?? 0) * (flip ? 1 : -1), px = x + dx, py = y + (o.bob ?? 0);
  L.rect(px - 0.15 * s, py - 0.5 * s, 0.1 * s, 0.3 * s, pal.hueso);
  L.rect(px + 0.05 * s, py - 0.5 * s, 0.1 * s, 0.3 * s, pal.hueso);
  L.rect(px - 0.18 * s, py - 0.22 * s, 0.36 * s, 0.32 * s, pal.hueso2);
  for (let i = 0; i < 3; i++) L.rect(px - 0.14 * s, py - 0.18 * s + i * 0.09 * s, 0.28 * s, 0.03 * s, pal.detalle);
  L.circ(px, py + 0.25 * s, 0.17 * s, pal.hueso);
  const lado = flip ? -1 : 1;
  L.circ(px + lado * 0.06 * s, py + 0.26 * s, 0.03 * s, "black");
  L.circ(px - lado * 0.06 * s, py + 0.26 * s, 0.03 * s, "black");
}

function dibujarWraith(L, x, y, o = {}) {
  const pal = PALETAS.wraith, s = o.escala ?? 0.95, flip = o.flip ?? true;
  const dx = 0.3 * (o.atacando ?? 0) * (flip ? 1 : -1), px = x + dx, py = y + (o.bob ?? 0);
  L.poligonoDatos([
    [px - 0.22 * s, py - 0.1 * s], [px - 0.24 * s, py - 0.45 * s], [px - 0.1 * s, py - 0.35 * s],
    [px, py - 0.5 * s], [px + 0.1 * s, py - 0.35 * s], [px + 0.24 * s, py - 0.45 * s],
    [px + 0.22 * s, py - 0.1 * s], [px, py + 0.1 * s],
  ], pal.cuerpo);
  L.circ(px, py + 0.22 * s, 0.17 * s, pal.cuerpo2);
  const lado = flip ? -1 : 1;
  L.circ(px + lado * 0.06 * s, py + 0.23 * s, 0.035 * s, pal.ojo);
  L.circ(px - lado * 0.06 * s, py + 0.23 * s, 0.035 * s, pal.ojo);
}

function dibujarDragon(L, x, y, o = {}) {
  const pal = PALETAS.dragon, s = o.escala ?? 1.6, flip = o.flip ?? true;
  const dx = 0.3 * (o.atacando ?? 0) * (flip ? 1 : -1), px = x + dx, py = y + (o.bob ?? 0), lado = flip ? -1 : 1;
  L.poligonoDatos([[px - lado * 0.1 * s, py + 0.1 * s], [px - lado * 0.55 * s, py + 0.45 * s], [px - lado * 0.35 * s, py + 0.0 * s], [px - lado * 0.5 * s, py - 0.2 * s]], pal.ala);
  L.poligonoDatos([[px + lado * 0.1 * s, py + 0.1 * s], [px + lado * 0.55 * s, py + 0.45 * s], [px + lado * 0.35 * s, py + 0.0 * s], [px + lado * 0.5 * s, py - 0.2 * s]], pal.ala);
  L.poligonoDatos([[px, py - 0.3 * s], [px + lado * 0.5 * s, py - 0.55 * s], [px + lado * 0.1 * s, py - 0.25 * s]], pal.piel2);
  L.circ(px, py - 0.05 * s, 0.32 * s, pal.piel);
  L.circ(px + lado * 0.3 * s, py + 0.15 * s, 0.2 * s, pal.piel);
  L.poligonoDatos([[px + lado * 0.45 * s, py + 0.1 * s], [px + lado * 0.68 * s, py + 0.08 * s], [px + lado * 0.45 * s, py + 0.0 * s]], pal.piel2);
  L.poligonoDatos([[px + lado * 0.18 * s, py + 0.32 * s], [px + lado * 0.25 * s, py + 0.5 * s], [px + lado * 0.3 * s, py + 0.3 * s]], pal.detalle);
  L.circ(px + lado * 0.35 * s, py + 0.17 * s, 0.035 * s, pal.detalle);
}

function dibujarSlime(L, x, y, o = {}) {
  const pal = PALETAS.slime, s = o.escala ?? 0.75, flip = o.flip ?? true;
  const dx = 0.25 * (o.atacando ?? 0) * (flip ? 1 : -1), px = x + dx, py = y + (o.bob ?? 0);
  L.elipse(px, py - 0.15 * s, 0.6 * s, 0.4 * s, pal.cuerpo);
  L.elipse(px, py + 0.02 * s, 0.46 * s, 0.4 * s, pal.cuerpo2);
  const lado = flip ? -1 : 1;
  L.circ(px + lado * 0.08 * s, py + 0.05 * s, 0.04 * s, pal.ojo);
  L.circ(px - lado * 0.08 * s, py + 0.05 * s, 0.04 * s, pal.ojo);
}

const DIBUJANTES = { slime: dibujarSlime, goblin: dibujarGoblin, esqueleto: dibujarEsqueleto, orco: dibujarOrco, wraith: dibujarWraith, dragon: dibujarDragon };
const dibujarMonstruo = (L, tipo, x, y, o) => DIBUJANTES[tipo](L, x, y, o);

/* ---------------------------------------------------------------- efectos */
function dibujarImpacto(L, x, y, intensidad = 1.0, escala = 1.0, color = "#fff066") {
  if (intensidad <= 0) return;
  const s = escala * (0.55 + 0.25 * intensidad), puntas = 8, pts = [];
  for (let i = 0; i < puntas * 2; i++) { const ang = Math.PI * i / puntas, r = i % 2 === 0 ? s : s * 0.4; pts.push([x + r * Math.cos(ang), y + r * Math.sin(ang)]); }
  L.g.globalAlpha = Math.min(1, 0.5 + 0.5 * intensidad);
  L.poligonoDatos(pts, color, "#ff8c00");
  L.g.globalAlpha = 1;
}

function dibujarEfectoMagico(L, x, y, intensidad = 1.0, color = "#7fd8ff") {
  if (intensidad <= 0) return;
  const r = 0.35 + 0.15 * intensidad;
  L.g.globalAlpha = 0.35 * intensidad; L.circ(x, y, r, color, "#e8fbff"); L.g.globalAlpha = 1;
  for (let i = 0; i < 5; i++) {
    const ang = i * (2 * Math.PI / 5) + intensidad * 2.0, rr = r * 1.6;
    L.g.globalAlpha = 0.8 * intensidad; L.circ(x + rr * Math.cos(ang), y + rr * Math.sin(ang), 0.05, "#ffffff", null); L.g.globalAlpha = 1;
  }
}

function dibujarEstadoSangrado(L, x, y, t = 0.0) {
  for (let i = 0; i < 2; i++) {
    const fase = (t * 1.3 + i * 0.6) % 1.0, gy = y - fase * 0.5, alpha = Math.max(0, 1 - fase);
    L.g.globalAlpha = alpha; L.circ(x - 0.1 + i * 0.2, gy, 0.045, "#c0392b", null); L.g.globalAlpha = 1;
  }
}
function dibujarEstadoVeneno(L, x, y, t = 0.0) {
  for (let i = 0; i < 2; i++) {
    const fase = (t * 0.9 + i * 0.5) % 1.0, gy = y + fase * 0.45, alpha = Math.max(0, 1 - fase) * 0.85;
    L.g.globalAlpha = alpha; L.circ(x + 0.12 - i * 0.24, gy, 0.04 + 0.02 * fase, "#8e44ad", null); L.g.globalAlpha = 1;
  }
}
function dibujarEstadoAturdido(L, x, y, t = 0.0) {
  for (let i = 0; i < 3; i++) {
    const ang = t * 4.0 + i * (2 * Math.PI / 3), ex = x + 0.22 * Math.cos(ang), ey = y + 0.08 * Math.sin(ang);
    L.poligonoRegular(ex, ey, 0.045, 5, "#ffe066", "#b8860b");
  }
}

function dibujarBarraHP(L, x, y, w, h, frac, colorLleno = "#3ddc55", colorVacio = "#4a1515") {
  frac = Math.max(0, Math.min(1, frac));
  L.rect(x, y, w, h, colorVacio);
  if (frac > 0) L.rect(x, y, w * frac, h, colorLleno, null);
}

function dibujarFondoMazmorra(L, ancho, alto) {
  const g = L.g;
  g.fillStyle = "#1b1424"; g.fillRect(0, 0, L.s * ancho, L.s * alto);   // ax.set_facecolor: fondo completo
  L.rect(0, 0, ancho, alto * 0.42, "#2e2338", null);                    // piso: franja INFERIOR (y de 0 a 0.42*alto)
  g.strokeStyle = "#241a30"; g.lineWidth = 1;
  for (let gx = 0; gx < ancho; gx += ancho / 10) {
    g.beginPath(); g.moveTo(L.X(gx), L.Y(0)); g.lineTo(L.X(gx), L.Y(alto * 0.42)); g.stroke();
  }
  for (const tx of [ancho * 0.08, ancho * 0.92]) {
    L.rect(tx - 0.03 * ancho, alto * 0.55, 0.06 * ancho, 0.3 * alto, "#3a2a1a", null);
    L.circ(tx, alto * 0.86, 0.035 * ancho, "#ffb347", null);
    L.circ(tx, alto * 0.86, 0.02 * ancho, "#ff6a00", null);
  }
}
