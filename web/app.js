/* Interfaz: conecta motor.js (reglas + agente), sprites.js (arte) y musica.js (audio) en una sola
 * pagina con dos modos para elegir, traduccion de InterfazAventura (aventura.py) y jugar() (duelo.py)
 * pero con botones HTML en vez de matplotlib.widgets.Button. */
"use strict";

const $ = (id) => document.getElementById(id);
const musica = new MusicaFondo();
let modo = null;          // 'aventura' | 'duelo'
let juego = null;         // instancia de Aventura o Duelo
let animando = false;

/* ---------------------------------------------------------------- texto sobre el canvas (como ax.text) */
Lienzo.prototype.texto = function (x, y, txt, { color = "white", tam = 9, alinear = "center", peso = "normal", base = "alphabetic" } = {}) {
  const g = this.g;
  g.fillStyle = color; g.textAlign = alinear; g.textBaseline = base;
  g.font = `${peso} ${Math.round(this.s * tam / 28)}px "Space Grotesk", sans-serif`;
  g.fillText(txt, this.X(x), this.Y(y));
};
Lienzo.prototype.cajaLog = function (texto) {
  if (!texto) return;
  const g = this.g, anchoCaja = 7.6, x0 = (10 - anchoCaja) / 2, yc = 7.8;
  g.font = `${Math.round(this.s * 9 / 28)}px "Space Grotesk", sans-serif`;
  const palabras = texto.split(" "), lineas = []; let actual = "";
  for (const p of palabras) {
    const prueba = actual ? actual + " " + p : p;
    if (g.measureText(prueba).width > anchoCaja * this.s - 24 && actual) { lineas.push(actual); actual = p; } else actual = prueba;
  }
  if (actual) lineas.push(actual);
  const alto = 0.55 + lineas.length * 0.42;
  g.fillStyle = "rgba(18,11,26,0.85)"; g.strokeStyle = "#5a4a73"; g.lineWidth = 1.4;
  const rx = this.X(x0), ry = this.Y(yc + alto / 2), rw = anchoCaja * this.s, rh = alto * this.s, r = 10;
  g.beginPath(); g.roundRect(rx, ry, rw, rh, r); g.fill(); g.stroke();
  g.fillStyle = "#f1f1f1"; g.textAlign = "center"; g.textBaseline = "middle";
  lineas.forEach((l, i) => g.fillText(l, this.X(5), ry + rh / 2 - ((lineas.length - 1) * 0.42 * this.s) / 2 + i * 0.42 * this.s));
};

/* ---------------------------------------------------------------- lienzo (canvas) */
const cv = $("lienzo");
function prepararLienzo() {
  const r = cv.getBoundingClientRect(), dpr = Math.min(window.devicePixelRatio || 1, 2);
  const px = Math.max(10, Math.round(r.width * dpr));
  if (cv.width !== px) { cv.width = px; cv.height = px; }
  const g = cv.getContext("2d");
  return new Lienzo(g, cv.width / 10);
}

/* ---------------------------------------------------------------- escena: un lado (heroe o monstruo) con efectos */
function dibujarLado(L, { tipo, paleta, monstruoTipo, x, y, escala, bob = 0, atacando = 0, magia = 0, golpe = 0, sangrado = 0, veneno = 0, aturdido = false, flip, t = 0 }) {
  if (tipo === "heroe") dibujarHeroe(L, x, y, { escala, bob, atacando, flip, paleta });
  else dibujarMonstruo(L, monstruoTipo, x, y, { escala, bob, atacando, flip });
  if (magia > 0) dibujarEfectoMagico(L, x + (flip ? -0.5 : 0.5), y + 0.15, magia);
  if (golpe > 0) dibujarImpacto(L, x, y + 1.0, golpe, 1.1);
  if (sangrado > 0) dibujarEstadoSangrado(L, x - 0.15, y + 1.15, t);
  if (veneno > 0) dibujarEstadoVeneno(L, x + 0.15, y + 1.15, t);
  if (aturdido) dibujarEstadoAturdido(L, x, y + 1.3, t);
}

function dibujarEscena(L, escena) {
  dibujarFondoMazmorra(L, 10, 10);
  const bobI = 0.08 * Math.sin(escena.t * 2.2) + (escena.izq.golpe > 0 ? 0.05 * escena.izq.golpe * Math.sin(escena.t * 45) : 0);
  const bobD = 0.08 * Math.sin(escena.t * 2.0 + 1.0) + (escena.der.golpe > 0 ? 0.05 * escena.der.golpe * Math.sin(escena.t * 45) : 0);
  dibujarLado(L, { ...escena.izq, x: 2.6, y: 4.2, bob: bobI, flip: false, t: escena.t });
  dibujarLado(L, { ...escena.der, x: 7.4, y: 4.2, bob: bobD, flip: true, t: escena.t });
  dibujarBarraHP(L, 0.8, 9.3, 3.5, 0.35, escena.izq.hpFrac, "#3ddc55");
  dibujarBarraHP(L, 5.7, 9.3, 3.5, 0.35, escena.der.hpFrac, "#e74c3c");
  L.texto(0.8, 9.7, escena.textoIzq, { color: "white", tam: 7.5, alinear: "left", base: "bottom" });
  L.texto(9.2, 9.7, escena.textoDer, { color: "white", tam: 7.5, alinear: "right", base: "bottom" });
  L.texto(5, 0.5, escena.titulo, { color: "#ffd27f", tam: 9, peso: "bold", base: "bottom" });
  L.cajaLog(escena.log);
}

function pintar(escena) { const L = prepararLienzo(); dibujarEscena(L, escena); }

/* ---------------------------------------------------------------- animar un turno (como _animar/_animar_turno) */
function animarTurno(anim, construirEscena, duracionMs) {
  animando = true; habilitarBotones(false);
  return new Promise((resolve) => {
    const t0 = performance.now();
    function paso(ahora) {
      const p = Math.min(1, (ahora - t0) / duracionMs), t = p * 6.0;
      const pico = (centro, ancho) => Math.max(0, 1 - Math.abs(p - centro) * ancho);
      const atacandoJ = anim.fisicoJ ? pico(0.25, 5) : 0, magiaJ = anim.magicoJ ? pico(0.3, 4) : 0;
      const atacandoE = anim.fisicoE ? pico(0.65, 5) : 0, magiaE = anim.magicoE ? pico(0.3, 4) : 0;
      const golpeD = anim.golpeE ? pico(0.38, 6) : 0, golpeI = anim.golpeJ ? pico(0.75, 6) : 0;
      pintar(construirEscena(t, atacandoJ, atacandoE, magiaJ, magiaE, golpeI, golpeD));
      if (p < 1) requestAnimationFrame(paso); else { animando = false; habilitarBotones(true); resolve(); }
    }
    requestAnimationFrame(paso);
  });
}
function habilitarBotones(on) { document.querySelectorAll("#zonaBotones button").forEach((b) => (b.disabled = !on)); }

/* ================================================================== MODO AVENTURA */
const NOMBRES_MOVE_VACIO = { nombre: "", desc: "" };

function escenaAventura(av, t, atJ, atE, maJ, maE, goI, goD) {
  const j = av.jugador, e = av.enemigo;
  return {
    t, titulo: `Piso ${av.piso} (mazmorra infinita)`, log: av.log,
    izq: { tipo: "heroe", escala: 2.1, atacando: atJ, magia: maJ, golpe: goI, sangrado: j.sangrado, veneno: j.veneno, aturdido: j.aturdido, hpFrac: j.hp / j.hpMax },
    der: { tipo: "monstruo", monstruoTipo: e.tipo, escala: 2.1, atacando: atE, magia: maE, golpe: goD, sangrado: e.sangrado, veneno: e.veneno, aturdido: e.aturdido, hpFrac: e.hp / e.hpMax },
    textoIzq: `${j.clase.nombre}  HP ${Math.max(0, j.hp)}/${j.hpMax}  MP ${j.mana}/${j.manaMax}  Pot ${j.pociones}`,
    textoDer: `${e.nombre}  HP ${Math.max(0, e.hp)}/${e.hpMax}`,
  };
}

function mostrarSeleccionClase() {
  const cont = $("zonaBotones"); cont.innerHTML = "";
  $("subtituloMenu").textContent = "Elige tu clase"; $("descMoves").textContent = "";
  const div = document.createElement("div"); div.className = "pantallaClase";
  for (const id of Object.keys(CFG.clases)) {
    const c = CFG.clases[id];
    const b = document.createElement("button"); b.className = "tarjetaClase"; b.type = "button";
    b.innerHTML = `<h3>${c.nombre}</h3><p>${c.desc}</p>`;
    b.onclick = () => elegirClase(id);
    div.appendChild(b);
  }
  cont.appendChild(div);
  pintarPlaceholder("Elige tu clase para entrar a la mazmorra…");
}
function elegirClase(id) {
  juego = new Aventura(); juego.elegirClase(id);
  musica.iniciar();
  mostrarMenuAventura();
}
function mostrarMenuAventura() {
  const av = juego; pintar(escenaAventura(av, 0, 0, 0, 0, 0, 0, 0));
  const cont = $("zonaBotones"); cont.innerHTML = "";
  $("subtituloMenu").textContent = ""; $("descMoves").textContent = "";
  const tieneMagia = av.jugador.clase.magicos.length > 0;
  const fila = document.createElement("div"); fila.className = "filaBotones";
  fila.appendChild(crearBoton("⚔️ Atacar", () => abrirSubmenu("fisico")));
  fila.appendChild(crearBoton("🛡️ Defender", () => resolverAventura(DEFENDER, null)));
  const bEsp = crearBoton(tieneMagia ? "✨ Especial" : "✨ Especial (–)", () => tieneMagia && abrirSubmenu("magico"));
  if (!tieneMagia) bEsp.disabled = true;
  fila.appendChild(bEsp);
  fila.appendChild(crearBoton("🧪 Curar", () => resolverAventura(CURAR, null)));
  cont.appendChild(fila);
}
function abrirSubmenu(tipo) {
  const av = juego, ids = tipo === "fisico" ? av.jugador.clase.fisicos : av.jugador.clase.magicos;
  const catalogo = tipo === "fisico" ? CFG.ataquesFisicos : CFG.ataquesMagicos;
  $("subtituloMenu").textContent = tipo === "fisico" ? "Ataques físicos" : "Hechizos";
  const cont = $("zonaBotones"); cont.innerHTML = "";
  const fila = document.createElement("div"); fila.className = "filaBotones";
  for (const id of ids) {
    const m = catalogo[id], costo = m.mana > 0 ? ` (-${m.mana} maná)` : "";
    const espera = av.jugador.recarga[m.id] || 0;
    const etiqueta = m.nombre + costo + (espera > 0 ? `  [recarga: ${espera} turno]` : "");
    const b = crearBoton(etiqueta, () => resolverAventura(tipo === "fisico" ? ATACAR : ESPECIAL, m));
    if (espera > 0) b.disabled = true;
    b.onmouseenter = () => ($("descMoves").textContent = m.desc);
    fila.appendChild(b);
  }
  cont.appendChild(fila);
  const volver = crearBoton("↩ Volver", () => { $("subtituloMenu").textContent = ""; $("descMoves").textContent = ""; mostrarMenuAventura(); });
  cont.appendChild(volver);
}
async function resolverAventura(accion, move) {
  const av = juego;
  av.jugarTurno(accion, move);
  await animarTurno(av.anim, (t, aj, ae, mj, me, gi, gd) => escenaAventura(av, t, aj, ae, mj, me, gi, gd), 650);
  if (av.estado === "fin") mostrarFinAventura();
  else if (av.estado === "piso_limpio") mostrarPisoLimpio();
  else mostrarMenuAventura();
}
function mostrarPisoLimpio() {
  pintar(escenaAventura(juego, 0, 0, 0, 0, 0, 0, 0));
  const cont = $("zonaBotones"); cont.innerHTML = "";
  $("subtituloMenu").textContent = ""; $("descMoves").textContent = "";
  cont.appendChild(crearBoton(`Continuar al Piso ${juego.piso + 1}`, () => { juego.siguientePiso(); mostrarMenuAventura(); }));
}
function mostrarFinAventura() {
  musica.detener();
  pintar(escenaAventura(juego, 0, 0, 0, 0, 0, 0, 0));
  const cont = $("zonaBotones"); cont.innerHTML = "";
  $("subtituloMenu").innerHTML = `<div class="pantallaFin"><h2>Llegaste al piso ${juego.piso}</h2></div>`;
  cont.appendChild(crearBoton("🔁 Jugar de nuevo", mostrarSeleccionClase));
}

/* ================================================================== MODO DUELO */
function escenaDuelo(d, t, atJ, atR, maJ, maR, goJ, goR) {
  return {
    t, titulo: "Duelo: Tu vs Agente-IA (Q-Learning)", log: d.log,
    izq: { tipo: "heroe", paleta: "heroe", escala: 2.1, atacando: atJ, magia: maJ, golpe: goJ, sangrado: d.jugador.sangrado, veneno: d.jugador.veneno, aturdido: d.jugador.aturdido, hpFrac: d.jugador.hp / d.jugador.hpMax },
    der: { tipo: "heroe", paleta: "rival", escala: 2.1, atacando: atR, magia: maR, golpe: goR, sangrado: d.rival.sangrado, veneno: d.rival.veneno, aturdido: d.rival.aturdido, hpFrac: d.rival.hp / d.rival.hpMax },
    textoIzq: `TU  HP ${d.jugador.hp}/${d.jugador.hpMax}  MP ${d.jugador.mana}/${d.jugador.manaMax}  Pot ${d.jugador.pociones}`,
    textoDer: `${d.rival.nombre}  HP ${d.rival.hp}/${d.rival.hpMax}  MP ${d.rival.mana}/${d.rival.manaMax}  Pot ${d.rival.pociones}`,
  };
}
function iniciarDuelo() {
  juego = new Duelo(); musica.iniciar(); mostrarMenuDuelo();
}
function mostrarMenuDuelo() {
  const d = juego; pintar(escenaDuelo(d, 0, 0, 0, 0, 0, 0, 0));
  $("subtituloMenu").textContent = ""; $("descMoves").textContent = "";
  const cont = $("zonaBotones"); cont.innerHTML = "";
  const fila = document.createElement("div"); fila.className = "filaBotones";
  fila.appendChild(crearBoton("⚔️ Atacar", () => resolverDuelo(ATACAR), "físico"));
  fila.appendChild(crearBoton("🛡️ Defender", () => resolverDuelo(DEFENDER)));
  fila.appendChild(crearBoton("✨ Especial", () => resolverDuelo(ESPECIAL), "mágico, -4 maná"));
  fila.appendChild(crearBoton("🧪 Curar", () => resolverDuelo(CURAR), "usa una poción"));
  cont.appendChild(fila);
}
async function resolverDuelo(accion) {
  const d = juego;
  d.turno(accion);
  await animarTurno({ fisicoJ: d.fueFisicoJugador, magicoJ: d.fueMagicoJugador, fisicoE: d.fueFisicoRival, magicoE: d.fueMagicoRival, golpeJ: d.golpeJugador, golpeE: d.golpeRival },
    (t, aj, ae, mj, me, gi, gd) => escenaDuelo(d, t, aj, ae, mj, me, gi, gd), 550);
  if (d.terminado) mostrarFinDuelo(); else mostrarMenuDuelo();
}
function mostrarFinDuelo() {
  musica.detener();
  pintar(escenaDuelo(juego, 0, 0, 0, 0, 0, 0, 0));
  const cont = $("zonaBotones"); cont.innerHTML = "";
  const txt = juego.ganador === "jugador" ? "¡GANASTE! Venciste al Agente-IA." : juego.ganador === "rival" ? "El Agente-IA te derrotó." : "¡Empate!";
  $("subtituloMenu").innerHTML = `<div class="pantallaFin"><h2>${txt}</h2></div>`;
  cont.appendChild(crearBoton("🔁 Jugar de nuevo", iniciarDuelo));
}

/* ---------------------------------------------------------------- utilidades de interfaz */
function crearBoton(texto, onclick, descHover) {
  const b = document.createElement("button"); b.className = "accion"; b.type = "button"; b.textContent = texto;
  if (descHover) b.innerHTML += `<small>${descHover}</small>`;
  b.onclick = onclick;
  return b;
}
function pintarPlaceholder(mensaje) {
  const L = prepararLienzo();
  dibujarFondoMazmorra(L, 10, 10);
  L.texto(5, 5, mensaje, { color: "#d8cce8", tam: 10, base: "middle" });
}

function cambiarModo(nuevo) {
  modo = nuevo; animando = false; musica.detener();
  $("pantallaModos").style.display = "none"; $("areaJuego").classList.add("activo");
  if (nuevo === "aventura") mostrarSeleccionClase(); else iniciarDuelo();
}
function volverAModos() {
  musica.detener(); modo = null; juego = null;
  $("areaJuego").classList.remove("activo"); $("pantallaModos").style.display = "grid";
}

/* ================================================================== VISUALIZACION DE LA TABLA Q */
const COLOR_ACCION = { 0: "#e74c3c", 1: "#3b82f6", 2: "#a855f7", 3: "#3ddc55" }; // Atacar/Defender/Especial/Curar
const ICONO_ACCION = { 0: "⚔️", 1: "🛡️", 2: "✨", 3: "🧪" };
let filtroTabla = { sala: 1, mana: 1, pociones: 3 };

function construirControlesTabla() {
  const cont = $("controlesTabla"); cont.innerHTML = "";
  const opcion = (valor, texto, actual) => `<option value="${valor}" ${valor === actual ? "selected" : ""}>${texto}</option>`;

  const lblSala = document.createElement("label");
  lblSala.innerHTML = "Sala (enemigo de entrenamiento)";
  const selSala = document.createElement("select");
  selSala.innerHTML = CFG.enemigos.map((e, i) => opcion(i, `${i}. ${e.nombre}`, filtroTabla.sala)).join("");
  selSala.onchange = () => { filtroTabla.sala = Number(selSala.value); dibujarGridTablaQ(); };
  lblSala.appendChild(selSala); cont.appendChild(lblSala);

  const lblMana = document.createElement("label");
  lblMana.innerHTML = "Maná (bucket)";
  const selMana = document.createElement("select");
  selMana.innerHTML = [0, 1, 2].map((m) => opcion(m, `${m}`, filtroTabla.mana)).join("");
  selMana.onchange = () => { filtroTabla.mana = Number(selMana.value); dibujarGridTablaQ(); };
  lblMana.appendChild(selMana); cont.appendChild(lblMana);

  const lblPot = document.createElement("label");
  lblPot.innerHTML = "Pociones";
  const selPot = document.createElement("select");
  selPot.innerHTML = [0, 1, 2, 3].map((p) => opcion(p, `${p}`, filtroTabla.pociones)).join("");
  selPot.onchange = () => { filtroTabla.pociones = Number(selPot.value); dibujarGridTablaQ(); };
  lblPot.appendChild(selPot); cont.appendChild(lblPot);
}

function dibujarGridTablaQ() {
  const grid = $("gridTablaQ"); grid.innerHTML = "";
  const nBuckets = 5, etiquetaHp = (b) => `${b * 20}-${b * 20 + 20}%`;

  const cabecera = document.createElement("div"); cabecera.className = "filaTablaQ cabecera";
  cabecera.innerHTML = `<span></span>` + Array.from({ length: nBuckets }, (_, hpE) => `<span>${etiquetaHp(hpE)}</span>`).join("");
  grid.appendChild(cabecera);

  for (let hpJ = nBuckets - 1; hpJ >= 0; hpJ--) {
    const fila = document.createElement("div"); fila.className = "filaTablaQ";
    const etFila = document.createElement("div"); etFila.className = "etiquetaFila"; etFila.textContent = etiquetaHp(hpJ);
    fila.appendChild(etFila);
    for (let hpE = 0; hpE < nBuckets; hpE++) {
      const estado = [filtroTabla.sala, hpJ, hpE, filtroTabla.mana, filtroTabla.pociones];
      const q = QTABLE[estado.join(",")];
      const celda = document.createElement("div"); celda.className = "celdaQ";
      if (!q) { celda.classList.add("vacia"); celda.textContent = "–"; }
      else {
        let mejor = 0; for (let a = 1; a < q.length; a++) if (q[a] > q[mejor]) mejor = a;
        celda.style.background = COLOR_ACCION[mejor] + "33"; celda.style.borderColor = COLOR_ACCION[mejor];
        celda.textContent = ICONO_ACCION[mejor];
        const tip = document.createElement("div"); tip.className = "q-tip";
        tip.textContent = [0, 1, 2, 3].map((a) => `${CFG.nombresAccion[a]}: ${q[a].toFixed(2)}`).join(" · ");
        celda.appendChild(tip);
      }
      fila.appendChild(celda);
    }
    grid.appendChild(fila);
  }
  const ejes = document.createElement("div"); ejes.className = "rotuloEjeX";
  ejes.textContent = "← HP del enemigo (filas = tu HP, de abajo hacia arriba) →";
  grid.appendChild(ejes);
}

function dibujarLeyendaTabla() {
  const leyenda = $("leyendaTabla");
  leyenda.innerHTML = [0, 1, 2, 3].map((a) => `<span><i style="background:${COLOR_ACCION[a]}"></i>${ICONO_ACCION[a]} ${CFG.nombresAccion[a]}</span>`).join("");
}

function mostrarTablaQ() {
  $("pantallaModos").style.display = "none"; $("areaTablaQ").classList.add("activo");
  construirControlesTabla(); dibujarGridTablaQ(); dibujarLeyendaTabla();
}
function volverDeTabla() {
  $("areaTablaQ").classList.remove("activo"); $("pantallaModos").style.display = "grid";
}

/* ---------------------------------------------------------------- prueba de paridad con Python (?prueba=1) */
async function pruebaParidad() {
  const r = await (await fetch("modelo/paridad.json")).json();
  let ok = 0;
  for (const c of r) if (decidirAccion(c.estado) === c.accion) ok++;
  const txt = `Paridad con Python: ${ok}/${r.length} casos idénticos`;
  $("pill").textContent = txt; window.__paridad = { total: r.length, ok };
  console.log(txt);
}

/* ---------------------------------------------------------------- arranque */
window.addEventListener("resize", () => { if (juego && !animando) { if (modo === "aventura") pintar(escenaAventura(juego, 0, 0, 0, 0, 0, 0, 0)); else if (modo === "duelo") pintar(escenaDuelo(juego, 0, 0, 0, 0, 0, 0, 0)); } });

(async () => {
  try {
    await cargarModelo();
    $("pill").className = "pill ok"; $("pill").textContent = `Modelo cargado · ${Object.keys(QTABLE).length} estados aprendidos`;
    $("btnModoAventura").onclick = () => cambiarModo("aventura");
    $("btnModoDuelo").onclick = () => cambiarModo("duelo");
    $("btnVolverModos").onclick = volverAModos;
    $("btnModoTabla").onclick = mostrarTablaQ;
    $("btnVolverTabla").onclick = volverDeTabla;
    $("pillMusica").onclick = () => { if (musica.ctx) { musica.detener(); $("pillMusica").textContent = "🔇 música"; } else { musica.iniciar(); $("pillMusica").textContent = "🔈 música"; } };
    if (new URLSearchParams(location.search).get("prueba")) await pruebaParidad();
  } catch (e) {
    $("pill").className = "pill error"; $("pill").textContent = "No se pudo cargar el modelo"; console.error(e);
  }
})();
