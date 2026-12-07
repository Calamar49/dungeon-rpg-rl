"""
Clase Agente: Q-Learning tabular.
Almacena la politica (tabla Q), define el factor de descuento (gamma) y el
factor de exploracion (epsilon), decide acciones (epsilon-greedy) y las
actualiza mediante la Ecuacion de Bellman:

    Q(s,a) <- Q(s,a) + alpha * [ r + gamma * max_a' Q(s',a') - Q(s,a) ]

Idea general (aprendizaje por refuerzo):
  - El agente NO recibe ejemplos de "la jugada correcta". Prueba acciones, el
    entorno le devuelve una recompensa (positiva si hizo daño / gano, negativa
    si recibio daño / murio) y con esa experiencia ajusta la tabla Q.
  - Q(s,a) = "cuanta recompensa total espero acumular si en el estado s hago la
    accion a y despues juego lo mejor posible". Cada estado s tiene una fila con
    4 numeros (uno por accion: ATACAR, DEFENDER, ESPECIAL, CURAR).
  - Tras miles de corridas, argmax(Q[s]) es la mejor accion conocida para s.
"""
import random
from collections import defaultdict

import numpy as np

from environment import N_ACCIONES


class Agente:
    def __init__(self, n_acciones=N_ACCIONES, alpha=0.15, gamma=0.95,
                 epsilon=1.0, epsilon_min=0.05, epsilon_decay=0.9992):
        self.n_acciones = n_acciones
        # alpha (0-1): cuanto pesa la experiencia nueva frente a lo que ya se sabia.
        #   0.15 = se corrige un 15 % del error en cada paso (aprende estable, sin saltos).
        self.alpha = alpha                  # ratio/velocidad de aprendizaje
        # gamma (0-1): cuanto importa el futuro. 0.95 = una recompensa dentro de
        #   10 turnos vale 0.95^10 ~ 60 % de una inmediata (el agente planifica a mediano plazo).
        self.gamma = gamma                  # tasa de descuento (recompensa futura)
        # epsilon: probabilidad de explorar (accion al azar). Empieza en 1.0 (todo
        #   exploracion) y decae hasta epsilon_min: al inicio prueba de todo, al final
        #   casi siempre explota lo aprendido.
        self.epsilon = epsilon              # factor de exploracion inicial
        self.epsilon_min = epsilon_min
        self.epsilon_decay = epsilon_decay  # se multiplica por este factor tras cada episodio
        # Tabla de politicas Q: estado -> array de valores Q por accion.
        # defaultdict: un estado nunca visto aparece con ceros (sin preferencia),
        # asi no hace falta enumerar todos los estados de antemano.
        self.q_table = defaultdict(lambda: np.zeros(self.n_acciones))

    def decidir_accion(self, estado):
        """Politica epsilon-greedy: explora al azar o explota lo aprendido."""
        if random.random() < self.epsilon:
            # EXPLORAR: accion al azar (necesario para descubrir jugadas mejores)
            return random.randrange(self.n_acciones)
        # EXPLOTAR: la accion con mayor valor Q conocido en este estado.
        # (con la fila en ceros argmax devuelve 0 = ATACAR)
        return int(np.argmax(self.q_table[estado]))

    def actualizar(self, estado, accion, recompensa, siguiente_estado, terminado):
        """Aplica la Ecuacion de Bellman para actualizar Q(estado, accion)."""
        q_actual = self.q_table[estado][accion]
        # Mejor valor que se espera obtener desde el estado siguiente. Si el
        # episodio termino (heroe muerto o mazmorra completa) no hay futuro: 0.
        mejor_q_siguiente = 0.0 if terminado else np.max(self.q_table[siguiente_estado])
        # "objetivo" = lo que realmente paso (recompensa) + lo que se espera despues.
        objetivo = recompensa + self.gamma * mejor_q_siguiente
        # Se mueve Q un paso de tamaño alpha hacia el objetivo; (objetivo - q_actual)
        # es el "error de prediccion temporal" (TD error).
        self.q_table[estado][accion] = q_actual + self.alpha * (objetivo - q_actual)

    def decaer_epsilon(self):
        """Reduce gradualmente la exploracion a medida que el agente aprende."""
        self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_decay)

    def guardar(self, ruta):
        """Guarda la tabla Q entrenada (q_table.pkl) para usarla luego en el juego."""
        import pickle
        with open(ruta, "wb") as f:
            pickle.dump(dict(self.q_table), f)

    def cargar(self, ruta):
        """Carga una tabla Q ya entrenada (el juego la usa con epsilon = 0)."""
        import pickle
        with open(ruta, "rb") as f:
            datos = pickle.load(f)
        self.q_table = defaultdict(lambda: np.zeros(self.n_acciones), datos)
