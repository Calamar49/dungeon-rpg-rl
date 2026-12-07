"""
Simulacion: ejecuta miles de corridas de mazmorra (episodios) para entrenar
al Agente en el Environment del RPG por turnos, usando Q-Learning.
Muestra con Matplotlib como mejora la tasa de victorias y el puntaje.

Uso:
    py -3.10 train.py

Bucle de entrenamiento (el corazon del aprendizaje por refuerzo):
    por cada episodio (una corrida completa de la mazmorra):
        estado = reset()
        mientras no termine:
            accion = agente.decidir_accion(estado)          # epsilon-greedy
            nuevo_estado, recompensa, fin = env.step(accion) # el entorno responde
            agente.actualizar(...)                           # Bellman: aprende de ese paso
        agente.decaer_epsilon()                              # explora un poco menos
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")  # backend sin ventana: solo guarda la imagen
import matplotlib.pyplot as plt

from environment import Environment, N_SALAS
from agent import Agente

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RUTA_Q_TABLE = os.path.join(BASE_DIR, "q_table.pkl")        # salida: la politica aprendida
RUTA_GRAFICO = os.path.join(BASE_DIR, "entrenamiento.png")  # salida: curvas de aprendizaje

N_EPISODIOS = 40000   # corridas de mazmorra para entrenar
VENTANA = 500         # tamaño de la media movil para suavizar las curvas


def simulacion():
    env = Environment()
    agente = Agente()

    # historiales por episodio, para graficar el progreso
    recompensas = []
    salas_superadas = []
    victorias = []

    for episodio in range(1, N_EPISODIOS + 1):
        estado = env.reset()          # nueva corrida: heroe nivel 1, sala 0
        recompensa_total = 0.0
        terminado = False

        while not terminado:
            # 1) el agente elige (al inicio casi todo al azar, luego explota lo aprendido)
            accion = agente.decidir_accion(estado)
            # 2) el entorno ejecuta el turno y devuelve estado nuevo + recompensa
            siguiente_estado, recompensa, terminado = env.step(accion)
            # 3) el agente corrige Q(estado, accion) con la ecuacion de Bellman
            agente.actualizar(estado, accion, recompensa, siguiente_estado, terminado)
            estado = siguiente_estado
            recompensa_total += recompensa

        agente.decaer_epsilon()       # menos exploracion en el siguiente episodio
        recompensas.append(recompensa_total)
        salas_superadas.append(env.sala_idx)
        victorias.append(1 if env.victoria_total else 0)

        # cada 2000 episodios se imprime un resumen de los ultimos 500
        if episodio % 2000 == 0:
            tasa_victoria = np.mean(victorias[-VENTANA:]) * 100
            prom_salas = np.mean(salas_superadas[-VENTANA:])
            prom_rec = np.mean(recompensas[-VENTANA:])
            print(f"Episodio {episodio:6d} | victorias (ult. {VENTANA}): {tasa_victoria:5.1f}% | "
                  f"salas superadas prom: {prom_salas:4.2f}/{N_SALAS} | recompensa prom: {prom_rec:7.2f} | "
                  f"epsilon: {agente.epsilon:.3f} | estados vistos: {len(agente.q_table)}")

    agente.guardar(RUTA_Q_TABLE)
    print(f"\nTabla Q guardada en {RUTA_Q_TABLE}")
    graficar_progreso(recompensas, salas_superadas, victorias)
    return agente, recompensas, salas_superadas, victorias


def media_movil(valores, ventana):
    """Promedio de los ultimos `ventana` valores: suaviza una curva muy ruidosa."""
    valores = np.array(valores, dtype=float)
    if len(valores) < ventana:
        return valores
    kernel = np.ones(ventana) / ventana
    return np.convolve(valores, kernel, mode="valid")


def graficar_progreso(recompensas, salas_superadas, victorias):
    """Genera entrenamiento.png: si el aprendizaje funciona, las tres curvas suben."""
    fig, axes = plt.subplots(1, 3, figsize=(16, 5))

    for ax, datos, color, titulo, ylabel in [
        (axes[0], recompensas, "#d84315", "Recompensa total por corrida", "Recompensa acumulada"),
        (axes[1], salas_superadas, "#00796b", "Salas superadas por corrida", f"Salas (de {N_SALAS})"),
        (axes[2], [v * 100 for v in victorias], "#1565c0", "Tasa de victoria (mazmorra completa)", "% victorias (media movil)"),
    ]:
        mm = media_movil(datos, VENTANA)
        if ax is axes[2]:
            ax.plot(np.arange(len(mm)) + VENTANA - 1, mm, color=color, linewidth=2)
        else:
            ax.plot(datos, color=color, alpha=0.25, linewidth=0.5)  # datos crudos (ruido)
            ax.plot(np.arange(len(mm)) + VENTANA - 1, mm, color=color, linewidth=2,
                    label=f"Media movil ({VENTANA})")                 # tendencia
            ax.legend()
        ax.set_title(titulo)
        ax.set_xlabel("Episodio (corrida de mazmorra)")
        ax.set_ylabel(ylabel)
        ax.grid(alpha=0.3)

    fig.tight_layout()
    fig.savefig(RUTA_GRAFICO, dpi=150)
    print(f"Grafico de progreso guardado en {RUTA_GRAFICO}")


if __name__ == "__main__":
    simulacion()
