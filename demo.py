"""
Demo visual: carga la tabla Q entrenada (q_table.pkl) y muestra al agente
recorriendo la mazmorra, sala por sala, usando Matplotlib (FuncAnimation).

Los fotogramas se precalculan en una lista (simulacion determinista) y la
animacion solo los indexa; esto evita depender de cuantas veces Matplotlib
invoca internamente la funcion de actualizacion al guardar el GIF.

Uso:
    py -3.10 demo.py            # ventana interactiva
    py -3.10 demo.py --gif      # guarda demo.gif en vez de abrir ventana
"""
import copy
import os
import sys

import numpy as np
import matplotlib
from PIL import Image

if "--gif" in sys.argv:
    matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.animation as animation

from environment import Environment
from agent import Agente

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RUTA_Q_TABLE = os.path.join(BASE_DIR, "q_table.pkl")
RUTA_GIF = os.path.join(BASE_DIR, "demo.gif")

PASOS_POR_TURNO = 4     # fotogramas de animacion (lunge + pausa) por cada decision del agente
MAX_TURNOS_DEMO = 35    # turnos maximos antes de forzar un reinicio de la mazmorra
TOTAL_FRAMES = 140      # total de fotogramas del GIF/animacion


def generar_fotogramas():
    """Corre la simulacion paso a paso y guarda una copia del estado del
    Environment en cada fotograma, para que el dibujo sea 100% determinista."""
    env = Environment()
    agente = Agente(epsilon=0.0)  # sin exploracion: solo explota lo aprendido
    agente.cargar(RUTA_Q_TABLE)
    estado = env.reset()

    fotogramas = []
    t = 0.0
    turno = 0

    while len(fotogramas) < TOTAL_FRAMES:
        if env.dungeon_terminada or turno >= MAX_TURNOS_DEMO:
            estado = env.reset()
            turno = 0

        accion = agente.decidir_accion(estado)
        snapshot_pre = copy.deepcopy(env)  # estado ANTES de resolver el turno (para el lunge inicial)
        estado, _, _ = env.step(accion)    # resuelve el turno: env ahora tiene el resultado final
        es_fisica = accion == 0   # Atacar: lunge con espada
        es_magica = accion == 2   # Especial: orbe magico (no se mueve del sitio)

        for sub in range(PASOS_POR_TURNO):
            t += 0.15
            progreso = sub / PASOS_POR_TURNO
            atacando_heroe = max(0.0, 1.0 - abs(progreso - 0.3) * 3) if es_fisica else 0.0
            magia_heroe = max(0.0, 1.0 - abs(progreso - 0.35) * 2.5) if es_magica else 0.0
            atacando_enemigo = max(0.0, 1.0 - abs(progreso - 0.75) * 4) if progreso >= 0.55 else 0.0
            golpe_enemigo = max(0.0, 1.0 - abs(progreso - 0.4) * 6) if ((es_fisica or es_magica) and progreso >= 0.3) else 0.0
            golpe_heroe = max(0.0, 1.0 - abs(progreso - 0.85) * 6) if progreso >= 0.7 else 0.0

            # el daño ya esta resuelto (step ya corrio); solo decidimos CUANDO revelarlo visualmente
            snap = snapshot_pre if progreso < 0.35 else env

            fotogramas.append((copy.deepcopy(snap), t, atacando_heroe, atacando_enemigo,
                                golpe_heroe, golpe_enemigo, magia_heroe))
            if len(fotogramas) >= TOTAL_FRAMES:
                break

        turno += 1

    return fotogramas


def _capturar_frame(fig):
    """Convierte el canvas actual en una imagen PIL independiente (con copia
    explicita del buffer), evitando el bug de Matplotlib/Pillow por el cual
    PillowWriter reutiliza el mismo buffer para todos los fotogramas guardados."""
    fig.canvas.draw()
    buf = np.asarray(fig.canvas.buffer_rgba())
    return Image.fromarray(buf.copy())


def main():
    fotogramas = generar_fotogramas()
    fig, ax = plt.subplots(figsize=(6.5, 6.5))

    if "--gif" in sys.argv:
        imagenes = []
        for env_snap, t, atacando_heroe, atacando_enemigo, golpe_heroe, golpe_enemigo, magia_heroe in fotogramas:
            env_snap.draw(ax, frame_t=t, atacando_heroe=atacando_heroe, atacando_enemigo=atacando_enemigo,
                          golpe_heroe=golpe_heroe, golpe_enemigo=golpe_enemigo, magia_heroe=magia_heroe)
            imagenes.append(_capturar_frame(fig).convert("RGB"))
        imagenes[0].save(RUTA_GIF, save_all=True, append_images=imagenes[1:],
                          duration=120, loop=0)
        print(f"Demo guardada en {RUTA_GIF}")
    else:
        def actualizar(i):
            env_snap, t, atacando_heroe, atacando_enemigo, golpe_heroe, golpe_enemigo, magia_heroe = fotogramas[i]
            env_snap.draw(ax, frame_t=t, atacando_heroe=atacando_heroe, atacando_enemigo=atacando_enemigo,
                          magia_heroe=magia_heroe,
                          golpe_heroe=golpe_heroe, golpe_enemigo=golpe_enemigo)
            return []

        anim = animation.FuncAnimation(fig, actualizar, frames=len(fotogramas), interval=120, blit=False)
        plt.show()


if __name__ == "__main__":
    main()
