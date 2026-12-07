/* Motor del juego: agente (tabla Q), reglas de Aventura (mazmorra infinita) y de Duelo (1 vs 1).
 * Traduccion directa de agent.py + aventura.py + duelo.py; los numeros (CFG, Q) vienen de
 * modelo/config.json y modelo/q_table.json, exportados por exportar_web.py desde el Python real. */
"use strict";

let CFG = null, QTABLE = null;

async function cargarModelo() {
  CFG = await (await fetch("modelo/config.json", { cache: "no-store" })).json();
  QTABLE = await (await fetch("modelo/q_table.json", { cache: "no-store" })).json();
}

/* ---------------------------------------------------------------- agente: tabla Q + argmax (agent.py) */
function decidirAccion(estado) {
  const clave = estado.join(",");
  const q = QTABLE[clave] || [0, 0, 0, 0];     // defaultdict(np.zeros) de Python: estado nuevo -> todo en 0
  let mejor = 0;
  for (let a = 1; a < q.length; a++) if (q[a] > q[mejor]) mejor = a;
  return mejor;                                  // np.argmax: ante empate, se queda con el primer indice (igual que JS aqui)
}

/* ---------------------------------------------------------------- environment.py: bucket() */
function bucket(valor, maximo, nBuckets) {
  if (maximo <= 0) return 0;
  const frac = Math.max(0, Math.min(0.999, valor / maximo));
  return Math.floor(frac * nBuckets);
}

const rand = () => Math.random();
function normal(media, desv) {                   // Box-Muller, equivalente a np.random.Generator.normal
  const u1 = Math.max(rand(), 1e-12), u2 = rand();
  return media + desv * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}

/* ================================================================== MODO AVENTURA (aventura.py) */
const { ATACAR, DEFENDER, ESPECIAL, CURAR } = { ATACAR: 0, DEFENDER: 1, ESPECIAL: 2, CURAR: 3 };

function crearPersonaje(claseId) {
  const c = CFG.clases[claseId], B = CFG.aventuraBase;
  return {
    claseId, clase: c,
    hpMax: Math.trunc(B.hp * c.hp_mult), hp: 0, manaMax: Math.trunc(B.mana * c.mana_mult), mana: 0,
    ataque: Math.round(B.ataque * c.ataque_mult), defensa: Math.round(B.defensa * c.defensa_mult),
    probCritico: c.prob_critico, pociones: 3, sangrado: 0, veneno: 0, aturdido: false, defendiendo: false,
    recarga: {},
  };
}
function iniciarPersonaje(j) { j.hp = j.hpMax; j.mana = j.manaMax; }
function enRecarga(j, move) { return (j.recarga[move.id] || 0) > 0; }

function generarEnemigo(piso) {
  const ciclo = CFG.monstruosCiclo, tipo = ciclo[(piso - 1) % ciclo.length], vuelta = Math.floor((piso - 1) / ciclo.length);
  const [hpBase, atkBase] = CFG.statsBaseMonstruo[tipo], Q = CFG.aventuraEquilibrio;
  const escala = 1 + Q.escalaEnemigo * (piso - 1), escalaAtk = 1 + Q.escalaAtaqueEnemigo * (piso - 1);
  const hp = Math.max(5, Math.trunc(hpBase * escala));
  const nombre = tipo[0].toUpperCase() + tipo.slice(1) + (vuelta > 0 ? ` (Nv.${vuelta + 1})` : "");
  return { tipo, nombre, hp, hpMax: hp, ataque: Math.max(1, Math.trunc(atkBase * Q.multAtaqueEnemigo * escalaAtk)), mana: 0, manaMax: 0,
           pociones: 0, sangrado: 0, veneno: 0, sangradoDano: 1, venenoDano: 1, aturdido: false, defendiendo: false };
}

class Aventura {
  constructor() { this.jugador = null; this.piso = 1; this.enemigo = null; this.log = ""; this.estado = "seleccion_clase"; this.anim = {}; }
  elegirClase(claseId) {
    this.jugador = crearPersonaje(claseId); iniciarPersonaje(this.jugador);
    this.piso = 1; this.enemigo = generarEnemigo(this.piso);
    this.log = `Entras a la mazmorra infinita como ${this.jugador.clase.nombre}.`; this.estado = "menu";
  }
  siguientePiso() {
    this.piso++;
    const j = this.jugador, Q = CFG.aventuraEquilibrio;
    j.hp = Math.min(j.hpMax, j.hp + Math.trunc(j.hpMax * Q.descansoHpFrac));
    j.mana = Math.min(j.manaMax, j.mana + Math.trunc(j.manaMax * Q.descansoManaFrac));
    if (this.piso % Q.pocionCadaPisos === 0) j.pociones++;
    j.sangrado = 0; j.veneno = 0; j.aturdido = false; j.recarga = {};
    this.enemigo = generarEnemigo(this.piso); this.estado = "menu";
  }
  _estadoEnemigo() {                               // misma inversion de roles que aventura.py:_estado_enemigo
    return [0, bucket(this.enemigo.hp, this.enemigo.hpMax, 5), bucket(this.jugador.hp, this.jugador.hpMax, 5), 0, 0];
  }
  _accionEnemigo() {
    let a = decidirAccion(this._estadoEnemigo());
    if (a === ESPECIAL || a === CURAR) a = ATACAR;  // el monstruo no tiene mana/pociones: improvisa un ataque
    return a;
  }
  _tickEstados() {
    const msj = [], j = this.jugador, e = this.enemigo, S = CFG.estados;
    if (j.sangrado > 0) { const d = Math.max(1, Math.trunc(j.hpMax * S.danoSangradoFrac)); j.hp = Math.max(0, j.hp - d); j.sangrado--; msj.push(`Sangras: -${d} HP.`); }
    if (j.veneno > 0) { const d = Math.max(1, Math.trunc(j.hpMax * S.danoVenenoFrac)); j.hp = Math.max(0, j.hp - d); j.veneno--; msj.push(`El veneno te quita ${d} HP.`); }
    if (e.sangrado > 0) { const d = e.sangradoDano; e.hp = Math.max(0, e.hp - d); e.sangrado--; msj.push(`${e.nombre} sangra: -${d} HP.`); }
    if (e.veneno > 0) { const d = e.venenoDano; e.hp = Math.max(0, e.hp - d); e.veneno--; msj.push(`El veneno daña a ${e.nombre}: -${d} HP.`); }
    return msj;
  }
  _calcularDano(ataqueBase, move, probCritico) {
    const base = ataqueBase * move.dano_mult, dano0 = Math.max(1, Math.trunc(normal(base, Math.max(0.6, base * 0.18))));
    const crit = rand() < probCritico;
    return [crit ? Math.trunc(dano0 * 1.8) : dano0, crit];
  }
  jugarTurno(accionJugador, moveJugador) {
    const j = this.jugador, e = this.enemigo, msj = this._tickEstados();
    this.anim = { fisicoJ: false, magicoJ: false, fisicoE: false, golpeJ: false, golpeE: false };
    if (j.hp <= 0 || e.hp <= 0) { this.log = msj.join("  "); this._revisarFin(); return; }
    const accionEnemigo = this._accionEnemigo(), moveEnemigo = CFG.ataquesFisicos.golpe;
    j.defendiendo = false; e.defendiendo = false;
    let danoJ = 0, danoE = 0, critJ = false, critE = false;

    if (j.aturdido) { j.aturdido = false; msj.push("¡Estas aturdido y no puedes actuar!"); }
    else if (accionJugador === DEFENDER) {
      j.defendiendo = true;
      const c = j.clase;
      msj.push(c.def_reduccion > 0 && c.def_evasion > 0 ? "Te pones en guardia: menos daño y chance de esquivar."
        : c.def_evasion > 0 ? "Te preparas para esquivar el próximo golpe."
        : "Te cubres con el escudo: recibirás la mitad del daño.");
    }
    else if (accionJugador === CURAR) {
      if (j.pociones > 0) { j.pociones--; const curado = Math.trunc(j.hpMax * 0.4), antes = j.hp; j.hp = Math.min(j.hpMax, j.hp + curado); msj.push(`Bebes una poción y recuperas ${j.hp - antes} HP.`); }
      else msj.push("No te quedan pociones.");
    } else if ((accionJugador === ATACAR || accionJugador === ESPECIAL) && moveJugador) {
      if (enRecarga(j, moveJugador)) msj.push(`${moveJugador.nombre} aún se está recargando.`);
      else if (moveJugador.mana > 0 && j.mana < moveJugador.mana) msj.push(`No tienes mana para ${moveJugador.nombre}.`);
      else {
        j.mana -= moveJugador.mana;
        if ((moveJugador.prob_aturdir || 0) > 0) j.recarga[moveJugador.id] = CFG.aventuraEquilibrio.recargaAturdir;
        [danoJ, critJ] = this._calcularDano(j.ataque, moveJugador, j.probCritico);
        this.anim.fisicoJ = moveJugador.tipo === "fisico"; this.anim.magicoJ = moveJugador.tipo === "magico";
        msj.push(`Usas ${moveJugador.nombre}: ${danoJ} de daño` + (critJ ? " ¡CRÍTICO!" : "") + ".");
      }
    }

    if (e.aturdido) { e.aturdido = false; msj.push(`${e.nombre} esta aturdido y no actua.`); }
    else if (accionEnemigo === DEFENDER) { e.defendiendo = true; msj.push(`${e.nombre} se pone en guardia.`); }
    else { [danoE, critE] = this._calcularDano(e.ataque, moveEnemigo, 0.08); this.anim.fisicoE = true; msj.push(`${e.nombre} ataca: ${danoE} de daño` + (critE ? " ¡CRÍTICO!" : "") + "."); }

    if (e.defendiendo) danoJ = Math.max(0, danoJ - 4);
    danoE = Math.max(0, danoE - j.defensa);
    if (j.defendiendo && danoE > 0) {               // Defender depende de la clase: % de reduccion y/o chance de esquivar
      if (rand() < j.clase.def_evasion) { danoE = 0; msj.push("¡Esquivas el ataque!"); }
      else danoE = Math.trunc(danoE * (1 - j.clase.def_reduccion));
    }

    e.hp = Math.max(0, e.hp - danoJ); j.hp = Math.max(0, j.hp - danoE);
    this.anim.golpeJ = danoE > 0; this.anim.golpeE = danoJ > 0;

    const S = CFG.estados, Q = CFG.aventuraEquilibrio;
    if (danoJ > 0 && moveJugador) {
      if (rand() < (moveJugador.prob_sangrado || 0)) {
        e.sangrado = S.duracionSangrado; e.sangradoDano = Math.max(1, Math.round(j.ataque * Q.sangradoFracAtaque));
        msj.push(`¡${e.nombre} queda Sangrando!`);
      }
      if (rand() < (moveJugador.prob_veneno || 0)) {
        e.veneno = S.duracionVeneno; e.venenoDano = Math.max(1, Math.round(j.ataque * Q.venenoFracAtaque));
        msj.push(`¡${e.nombre} queda Envenenado!`);
      }
      if (rand() < (moveJugador.prob_aturdir || 0)) { e.aturdido = true; msj.push(`¡${e.nombre} queda Aturdido!`); }
    }
    if (danoE > 0 && rand() < 0.15) { j.sangrado = S.duracionSangrado; msj.push("¡Quedas Sangrando!"); }

    j.mana = Math.min(j.manaMax, j.mana + 1);
    j.recarga = Object.fromEntries(Object.entries(j.recarga).map(([k, v]) => [k, v - 1]).filter(([, v]) => v > 0));
    this.log = msj.join("  ");
    this._revisarFin();
  }
  _revisarFin() {
    const j = this.jugador, e = this.enemigo;
    if (j.hp <= 0) { this.estado = "fin"; this.log += `   Caes en el piso ${this.piso}.`; }
    else if (e.hp <= 0) { this.estado = "piso_limpio"; this.log += `   ¡Derrotaste a ${e.nombre}! Piso ${this.piso} superado.`; }
  }
}

/* ================================================================== MODO DUELO (duelo.py) */
function crearCombatiente(nombre) {
  const H = CFG.heroe;
  return { nombre, hpMax: H.hpMax, hp: H.hpMax, manaMax: H.manaMax, mana: H.manaMax, ataque: H.ataque, defensa: H.defensa,
           pociones: CFG.pocionesIniciales, defendiendo: false, sangrado: 0, veneno: 0, aturdido: false };
}

class Duelo {
  constructor() {
    this.jugador = crearCombatiente("Tu"); this.rival = crearCombatiente("Agente-IA");
    this.log = "¡Comienza el duelo!"; this.terminado = false; this.ganador = null;
    this.golpeJugador = 0; this.golpeRival = 0;
    this.fueFisicoJugador = this.fueMagicoJugador = this.fueFisicoRival = this.fueMagicoRival = false;
  }
  estadoRival() { return [0, bucket(this.rival.hp, this.rival.hpMax, 5), bucket(this.jugador.hp, this.jugador.hpMax, 5), bucket(this.rival.mana, this.rival.manaMax, 3), Math.min(this.rival.pociones, 3)]; }
  _tickEstados() {
    const msj = []; let alguienMurio = false; const S = CFG.estados;
    for (const c of [this.jugador, this.rival]) {
      if (c.sangrado > 0) { const d = Math.max(1, Math.trunc(c.hpMax * S.danoSangradoFrac)); c.hp = Math.max(0, c.hp - d); c.sangrado--; msj.push(`${c.nombre} sangra: -${d} HP.`); }
      if (c.veneno > 0) { const d = Math.max(1, Math.trunc(c.hpMax * S.danoVenenoFrac)); c.hp = Math.max(0, c.hp - d); c.veneno--; msj.push(`El veneno daña a ${c.nombre}: -${d} HP.`); }
    }
    alguienMurio = this.jugador.hp <= 0 || this.rival.hp <= 0;
    return [msj, alguienMurio];
  }
  _resolverAccion(c, accion) {
    c.defendiendo = false;
    if (accion === ATACAR) { const d = Math.max(1, Math.trunc(normal(c.ataque, 1.5))); return [d, true, false, `${c.nombre} ataca (fisico) por ${d} de daño.`]; }
    if (accion === DEFENDER) { c.defendiendo = true; return [0, false, false, `${c.nombre} se pone en guardia.`]; }
    if (accion === ESPECIAL) {
      if (c.mana >= 4) { c.mana -= 4; const d = Math.max(2, Math.trunc(normal(c.ataque * 2.1, 2.0))); return [d, false, true, `${c.nombre} lanza un golpe magico: ${d} de daño.`]; }
      return [0, false, false, `${c.nombre} no tiene mana para el especial.`];
    }
    if (accion === CURAR) {
      if (c.pociones > 0) { c.pociones--; const curado = Math.trunc(c.hpMax * 0.4), antes = c.hp; c.hp = Math.min(c.hpMax, c.hp + curado); return [0, false, false, `${c.nombre} se cura ${c.hp - antes} HP.`]; }
      return [0, false, false, `${c.nombre} no tiene pociones.`];
    }
    return [0, false, false, ""];
  }
  turno(accionJugador) {
    if (this.terminado) return;
    const [msj, alguienMurio] = this._tickEstados();
    this.golpeJugador = 0; this.golpeRival = 0;
    this.fueFisicoJugador = this.fueMagicoJugador = this.fueFisicoRival = this.fueMagicoRival = false;
    if (alguienMurio) { this.log = msj.join(" "); this._revisarFin(); return; }

    const accionRival = decidirAccion(this.estadoRival());
    this.jugadorAturdidoEsteTurno = this.jugador.aturdido; this.rivalAturdidoEsteTurno = this.rival.aturdido;
    let danoJ, mj, danoR, mr;
    if (this.jugador.aturdido) { this.jugador.aturdido = false; danoJ = 0; mj = "¡Estas aturdido y no puedes actuar!"; }
    else [danoJ, this.fueFisicoJugador, this.fueMagicoJugador, mj] = this._resolverAccion(this.jugador, accionJugador);
    if (this.rival.aturdido) { this.rival.aturdido = false; danoR = 0; mr = `${this.rival.nombre} esta aturdido y no actua.`; }
    else [danoR, this.fueFisicoRival, this.fueMagicoRival, mr] = this._resolverAccion(this.rival, accionRival);

    danoJ = this.rival.defendiendo ? Math.max(0, danoJ - this.rival.defensa * 2) : Math.max(0, danoJ - this.rival.defensa);
    danoR = this.jugador.defendiendo ? Math.max(0, danoR - this.jugador.defensa * 2) : Math.max(0, danoR - this.jugador.defensa);
    this.rival.hp = Math.max(0, this.rival.hp - danoJ); this.jugador.hp = Math.max(0, this.jugador.hp - danoR);
    this.golpeRival = danoJ > 0 ? 1 : 0; this.golpeJugador = danoR > 0 ? 1 : 0;

    const S = CFG.estados;
    if (danoJ > 0 && this.fueFisicoJugador && rand() < S.probSangrado) { this.rival.sangrado = S.duracionSangrado; msj.push(`¡${this.rival.nombre} queda Sangrando!`); }
    if (danoJ > 0 && this.fueMagicoJugador) {
      if (rand() < S.probVeneno) { this.rival.veneno = S.duracionVeneno; msj.push(`¡${this.rival.nombre} queda Envenenado!`); }
      if (rand() < S.probAturdir) { this.rival.aturdido = true; msj.push(`¡${this.rival.nombre} queda Aturdido!`); }
    }
    if (danoR > 0 && this.fueFisicoRival && rand() < S.probSangrado) { this.jugador.sangrado = S.duracionSangrado; msj.push("¡Quedas Sangrando!"); }
    if (danoR > 0 && this.fueMagicoRival) {
      if (rand() < S.probVeneno) { this.jugador.veneno = S.duracionVeneno; msj.push("¡Quedas Envenenado!"); }
      if (rand() < S.probAturdir) { this.jugador.aturdido = true; msj.push("¡Quedas Aturdido!"); }
    }
    this.jugador.mana = Math.min(this.jugador.manaMax, this.jugador.mana + 1);
    this.rival.mana = Math.min(this.rival.manaMax, this.rival.mana + 1);
    msj.push(mj, mr); this.log = msj.join("  ");
    this._revisarFin();
    return accionRival;
  }
  _revisarFin() {
    if (this.jugador.hp <= 0 && this.rival.hp <= 0) { this.terminado = true; this.ganador = "empate"; this.log += "   ¡Ambos caen! Empate."; }
    else if (this.rival.hp <= 0) { this.terminado = true; this.ganador = "jugador"; this.log += `   ¡Derrotaste a ${this.rival.nombre}!`; }
    else if (this.jugador.hp <= 0) { this.terminado = true; this.ganador = "rival"; this.log += `   ${this.rival.nombre} te derrota.`; }
  }
}
