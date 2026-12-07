"""Exporta todo lo que la version web necesita, leyendo los datos REALES del proyecto
(nunca transcritos a mano), para que web/ sea un espejo fiel de environment.py, ataques.py
y la tabla Q entrenada.

    python exportar_web.py

Genera:
    web/modelo/q_table.json     la tabla Q (clave = estado como texto "s,h,e,m,p" -> [4 valores])
    web/modelo/config.json      enemigos, clases, ataques, constantes de environment.py
    web/modelo/paridad.json     casos de prueba: estado -> accion elegida por Python (epsilon=0),
                                 para comprobar que el JS elige EXACTAMENTE lo mismo
"""
import json
import pickle
import random

import numpy as np

import ataques
import environment as E
import aventura as A
from agent import Agente

RUTA_Q = "q_table.pkl"


def exportar_tabla():
    with open(RUTA_Q, "rb") as f:
        datos = pickle.load(f)
    # tuple(int,...) -> "a,b,c,d,e" para que sea una clave JSON valida
    return {",".join(map(str, estado)): [float(x) for x in valores] for estado, valores in datos.items()}


def exportar_config():
    return {
        "acciones": {"ATACAR": E.ATACAR, "DEFENDER": E.DEFENDER, "ESPECIAL": E.ESPECIAL, "CURAR": E.CURAR},
        "nombresAccion": E.NOMBRES_ACCION,
        "enemigos": E.ENEMIGOS,
        "nSalas": E.N_SALAS,
        "maxTurnosPorSala": E.MAX_TURNOS_POR_SALA,
        "pocionesIniciales": E.POCIONES_INICIALES,
        "heroe": {"hpMax": E.HEROE_HP_MAX, "manaMax": E.HEROE_MANA_MAX, "ataque": E.HEROE_ATAQUE, "defensa": E.HEROE_DEFENSA},
        "levelThresholds": E.LEVEL_THRESHOLDS,
        "estados": {
            "probSangrado": E.PROB_SANGRADO, "probSangradoEnemigo": E.PROB_SANGRADO_ENEMIGO,
            "probVeneno": E.PROB_VENENO, "probAturdir": E.PROB_ATURDIR,
            "duracionSangrado": E.DURACION_SANGRADO, "duracionVeneno": E.DURACION_VENENO,
            "danoSangradoFrac": E.DANO_SANGRADO_FRAC, "danoVenenoFrac": E.DANO_VENENO_FRAC,
        },
        "ataquesFisicos": ataques.ATAQUES_FISICOS,
        "ataquesMagicos": ataques.ATAQUES_MAGICOS,
        "clases": ataques.CLASES,
        # constantes de aventura.py (mazmorra infinita), transcritas aqui para no importar ese modulo
        # (aventura.py crea una figura de Matplotlib al importarse en algunos entornos); se listan explicitamente
        # y una prueba de paridad las compara contra los valores reales de aventura.py.
        "monstruosCiclo": A.MONSTRUOS_CICLO,
        "statsBaseMonstruo": A.STATS_BASE_MONSTRUO,
        "aventuraBase": {"hp": A.HP_BASE, "mana": A.MANA_BASE, "ataque": A.ATAQUE_BASE, "defensa": A.DEFENSA_BASE},
        "aventuraEquilibrio": {
            "escalaEnemigo": A.ESCALA_ENEMIGO, "escalaAtaqueEnemigo": A.ESCALA_ATAQUE_ENEMIGO,
            "multAtaqueEnemigo": A.MULT_ATAQUE_ENEMIGO, "descansoHpFrac": A.DESCANSO_HP_FRAC,
            "descansoManaFrac": A.DESCANSO_MANA_FRAC, "pocionCadaPisos": A.POCION_CADA_PISOS,
            "recargaAturdir": A.RECARGA_ATURDIR, "sangradoFracAtaque": A.SANGRADO_FRAC_ATAQUE,
            "venenoFracAtaque": A.VENENO_FRAC_ATAQUE,
        },
    }


def casos_paridad(n=400, seed=12345):
    """Genera pares (estado, accion) consultando la MISMA tabla con epsilon=0, para que el
    JS los reproduzca exactamente (misma funcion argmax, mismo desempate)."""
    agente = Agente(epsilon=0.0)
    agente.cargar(RUTA_Q)
    rng = random.Random(seed)
    estados = list(agente.q_table.keys())
    rng.shuffle(estados)
    casos = []
    for estado in estados[:n]:
        accion = agente.decidir_accion(estado)
        casos.append({"estado": list(estado), "accion": accion})
    # ademas, algunos estados NUNCA vistos en el entrenamiento (deben dar [0,0,0,0] -> accion 0)
    nuevos = [(5, 4, 4, 2, 3), (0, 0, 0, 0, 0), (3, 2, 1, 1, 1)]
    for estado in nuevos:
        if estado not in agente.q_table:
            casos.append({"estado": list(estado), "accion": agente.decidir_accion(estado)})
    return casos


if __name__ == "__main__":
    with open("web/modelo/q_table.json", "w", encoding="utf-8") as f:
        json.dump(exportar_tabla(), f, ensure_ascii=False, separators=(",", ":"))
    with open("web/modelo/config.json", "w", encoding="utf-8") as f:
        json.dump(exportar_config(), f, ensure_ascii=False, indent=2)
    with open("web/modelo/paridad.json", "w", encoding="utf-8") as f:
        json.dump(casos_paridad(), f, ensure_ascii=False, indent=2)
    print("Exportado: web/modelo/q_table.json, config.json, paridad.json")
