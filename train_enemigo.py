"""
Entrena el CEREBRO DEL ENEMIGO del modo Aventura con Q-Learning.

Por que existe: train.py entrena al HEROE en un entorno aparte (environment.py), y esa
tabla no sirve para el enemigo del modo Aventura. Aqui el agente juega COMO EL ENEMIGO,
dentro de las reglas reales de aventura.py, contra distintos "jugadores simulados" con
habitos distintos (agresivo, defensivo, curandero, ciclico, aleatorio...). Asi aprende a
contrarrestar patrones: p. ej. embestir cuando el jugador se cura, defenderse cuando va a
atacar fuerte, etc.

Acciones del enemigo: 0 Atacar | 1 Defenderse (recibe la mitad) | 2 Embestir (+60% daño,
pero queda expuesto y recibe +25%).
Estado: (vida enemigo, vida jugador, penultima accion del jugador, ultima accion del jugador).
Recompensa: +0.15 por daño al jugador, -0.10 por daño recibido, +8 si vence, -8 si pierde.

Uso:
    python train_enemigo.py            # entrena y guarda q_table_enemigo.pkl + entrenamiento_enemigo.png
"""
import os
import random

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import aventura as av
from agent import Agente
from ataques import ATAQUES_FISICOS, ATAQUES_MAGICOS, CLASES
from environment import ATACAR, DEFENDER, ESPECIAL, CURAR

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RUTA_GRAFICO = os.path.join(BASE_DIR, "entrenamiento_enemigo.png")

N_EPISODIOS = 30000
MAX_TURNOS = 80
VENTANA = 1000
ESTILOS = ["agresivo", "defensivo", "curandero", "ciclico", "fuerte", "aleatorio"]


# ---------------------------------------------------------------- jugadores simulados
def _disp(j, m):
    return j.recarga.get(m["id"], 0) == 0 and (m["mana"] == 0 or j.mana >= m["mana"])


def _mejor_ataque(g):
    """El ataque de mas daño disponible para la clase del jugador."""
    j = g.jugador
    if j.clase_id == "mago":
        if _disp(j, ATAQUES_MAGICOS["bola_fuego"]):
            return ESPECIAL, ATAQUES_MAGICOS["bola_fuego"]
        return ATACAR, ATAQUES_FISICOS["golpe_debil"]
    return ATACAR, ATAQUES_FISICOS["golpe"]


def accion_jugador(g, estilo, turno):
    """Elige la jugada del jugador simulado segun su estilo (su 'patron' de juego)."""
    j, e, rng = g.jugador, g.enemigo, g.rng
    if estilo == "aleatorio":
        r = rng.random()
        if r < 0.15:
            return DEFENDER, None
        if r < 0.25 and j.pociones > 0:
            return CURAR, None
        return _mejor_ataque(g)
    if estilo == "defensivo":
        if j.hp < 0.7 * j.hp_max and rng.random() < 0.5:
            return DEFENDER, None
        if j.hp < 0.3 * j.hp_max and j.pociones > 0:
            return CURAR, None
        return _mejor_ataque(g)
    if estilo == "curandero":
        if j.hp < 0.5 * j.hp_max and j.pociones > 0:
            return CURAR, None
        return _mejor_ataque(g)
    if estilo == "ciclico":  # patron fijo: ataca, ataca, defiende...
        return (DEFENDER, None) if turno % 3 == 2 else _mejor_ataque(g)
    if estilo == "fuerte":  # como un humano habil: aturde, mantiene sangrado/veneno, cura a tiempo
        if j.hp < 0.35 * j.hp_max and j.pociones > 0:
            return CURAR, None
        if j.clase_id == "guerrero":
            st = ATAQUES_FISICOS["golpe_aturdidor"]
            if not e["aturdido"] and _disp(j, st):
                return ATACAR, st
            return ATACAR, ATAQUES_FISICOS["estocada_sangrante" if e["sangrado"] == 0 else "golpe"]
        if j.clase_id == "mago":
            for mid in ("onda_aturdidora", "toque_venenoso", "bola_fuego"):
                m = ATAQUES_MAGICOS[mid]
                if mid == "onda_aturdidora" and e["aturdido"]:
                    continue
                if mid == "toque_venenoso" and e["veneno"] > 0:
                    continue
                if _disp(j, m):
                    return ESPECIAL, m
            return ATACAR, ATAQUES_FISICOS["golpe_debil"]
        if e["veneno"] == 0 and _disp(j, ATAQUES_MAGICOS["toque_venenoso"]):
            return ESPECIAL, ATAQUES_MAGICOS["toque_venenoso"]
        return ATACAR, ATAQUES_FISICOS["estocada_sangrante" if e["sangrado"] == 0 else "golpe"]
    return _mejor_ataque(g)  # agresivo


# ---------------------------------------------------------------- un episodio = una pelea
def pelea(agente, estilo, clase, piso, aprende=True):
    """Simula una pelea completa. Devuelve (gano_enemigo, daño_total_al_jugador, turnos)."""
    g = av.Aventura(agente=agente)
    g.rng = np.random.default_rng()
    g.elegir_clase(clase)
    g.piso = piso
    g.enemigo = av.generar_enemigo(piso)
    hp0 = g.jugador.hp
    turno = 0
    av.APRENDE_EN_JUEGO = aprende
    while g.estado == "menu" and turno < MAX_TURNOS:
        acc, mv = accion_jugador(g, estilo, turno)
        g.jugar_turno(acc, mv)
        turno += 1
    return g.jugador.hp <= 0, hp0 - g.jugador.hp, turno


def evaluar(agente, n=600):
    """Mide al enemigo con epsilon=0 y sin seguir aprendiendo, por estilo de jugador."""
    eps = agente.epsilon
    agente.epsilon = 0.0
    res = {}
    for estilo in ESTILOS:
        gana, dano = 0, 0
        for _ in range(n):
            gw, d, _t = pelea(agente, estilo, random.choice(list(CLASES)), random.randint(2, 8), aprende=False)
            gana += gw
            dano += d
        res[estilo] = (100 * gana / n, dano / n)
    agente.epsilon = eps
    return res


def entrenar():
    agente = Agente(n_acciones=av.N_ACCIONES_ENEMIGO, alpha=0.15, gamma=0.95,
                    epsilon=1.0, epsilon_min=0.05, epsilon_decay=0.9998)
    victorias = []
    for ep in range(1, N_EPISODIOS + 1):
        gw, _d, _t = pelea(agente, random.choice(ESTILOS), random.choice(list(CLASES)), random.randint(1, 9))
        victorias.append(1 if gw else 0)
        agente.decaer_epsilon()
        if ep % 3000 == 0:
            print(f"Episodio {ep:6d} | enemigo gana (ult. {VENTANA}): {100*np.mean(victorias[-VENTANA:]):5.1f}% | "
                  f"epsilon {agente.epsilon:.3f} | estados vistos {len(agente.q_table)}", flush=True)
    agente.guardar(av.RUTA_Q_ENEMIGO)
    print(f"\nTabla Q del enemigo guardada en {av.RUTA_Q_ENEMIGO}")

    # comparacion contra el enemigo "tonto" (siempre ataca = tabla vacia)
    base = Agente(n_acciones=av.N_ACCIONES_ENEMIGO, epsilon=0.0)
    r_base, r_ia = evaluar(base), evaluar(agente)
    print("\nEstilo del jugador | % victorias enemigo (tonto -> entrenado) | daño medio al jugador (tonto -> entrenado)")
    for e in ESTILOS:
        print(f"{e:18s} | {r_base[e][0]:5.1f}% -> {r_ia[e][0]:5.1f}% | {r_base[e][1]:5.1f} -> {r_ia[e][1]:5.1f}")

    mm = np.convolve(victorias, np.ones(VENTANA) / VENTANA, mode="valid") * 100
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.5))
    ax[0].plot(np.arange(len(mm)) + VENTANA - 1, mm, color="#c62828", linewidth=2)
    ax[0].set_title("Victorias del enemigo durante el entrenamiento")
    ax[0].set_xlabel("Episodio (pelea)"); ax[0].set_ylabel(f"% victorias (media movil {VENTANA})"); ax[0].grid(alpha=0.3)
    x = np.arange(len(ESTILOS)); w = 0.38
    ax[1].bar(x - w / 2, [r_base[e][0] for e in ESTILOS], w, label="Enemigo tonto (siempre ataca)", color="#9e9e9e")
    ax[1].bar(x + w / 2, [r_ia[e][0] for e in ESTILOS], w, label="Enemigo entrenado (Q-Learning)", color="#c62828")
    ax[1].set_xticks(x); ax[1].set_xticklabels(ESTILOS, rotation=20)
    ax[1].set_ylabel("% de peleas que gana el enemigo"); ax[1].set_title("Evaluacion por estilo de jugador"); ax[1].legend(); ax[1].grid(alpha=0.3, axis="y")
    fig.tight_layout(); fig.savefig(RUTA_GRAFICO, dpi=150)
    print(f"Grafico guardado en {RUTA_GRAFICO}")


if __name__ == "__main__":
    entrenar()
