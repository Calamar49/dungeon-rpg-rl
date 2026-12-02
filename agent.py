"""
Clase Agente: Q-Learning tabular.
Almacena la politica (tabla Q), define el factor de descuento (gamma) y el
factor de exploracion (epsilon), decide acciones (epsilon-greedy) y las
actualiza mediante la Ecuacion de Bellman:

    Q(s,a) <- Q(s,a) + alpha * [ r + gamma * max_a' Q(s',a') - Q(s,a) ]
"""
import random
from collections import defaultdict

import numpy as np

from environment import N_ACCIONES


class Agente:
    def __init__(self, n_acciones=N_ACCIONES, alpha=0.15, gamma=0.95,
                 epsilon=1.0, epsilon_min=0.05, epsilon_decay=0.9992):
        self.n_acciones = n_acciones
        self.alpha = alpha                  # ratio/velocidad de aprendizaje
        self.gamma = gamma                  # tasa de descuento (recompensa futura)
        self.epsilon = epsilon              # factor de exploracion inicial
        self.epsilon_min = epsilon_min
        self.epsilon_decay = epsilon_decay
        # Tabla de politicas Q: estado -> array de valores Q por accion
        self.q_table = defaultdict(lambda: np.zeros(self.n_acciones))

    def decidir_accion(self, estado):
        """Politica epsilon-greedy: explora al azar o explota lo aprendido."""
        if random.random() < self.epsilon:
            return random.randrange(self.n_acciones)
        return int(np.argmax(self.q_table[estado]))

    def actualizar(self, estado, accion, recompensa, siguiente_estado, terminado):
        """Aplica la Ecuacion de Bellman para actualizar Q(estado, accion)."""
        q_actual = self.q_table[estado][accion]
        mejor_q_siguiente = 0.0 if terminado else np.max(self.q_table[siguiente_estado])
        objetivo = recompensa + self.gamma * mejor_q_siguiente
        self.q_table[estado][accion] = q_actual + self.alpha * (objetivo - q_actual)

    def decaer_epsilon(self):
        """Reduce gradualmente la exploracion a medida que el agente aprende."""
        self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_decay)

    def guardar(self, ruta):
        import pickle
        with open(ruta, "wb") as f:
            pickle.dump(dict(self.q_table), f)

    def cargar(self, ruta):
        import pickle
        with open(ruta, "rb") as f:
            datos = pickle.load(f)
        self.q_table = defaultdict(lambda: np.zeros(self.n_acciones), datos)
