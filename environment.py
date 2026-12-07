"""
Clase Environment: logica de un RPG de mazmorra por turnos.
Un heroe recorre varias salas, cada una con un enemigo distinto y mas dificil
que el anterior. En cada turno el Agente elige una accion de combate.
El environment controla el daño, las curaciones, el mana, las vidas (HP),
la progresion de nivel y las recompensas; y sabe dibujar el frame actual.
"""
import numpy as np

from sprites import (dibujar_heroe, dibujar_monstruo, dibujar_barra_hp,
                      dibujar_fondo_mazmorra, dibujar_impacto, dibujar_efecto_magico,
                      dibujar_estado_sangrado, dibujar_estado_veneno, dibujar_estado_aturdido)

# --- acciones del heroe ---
ATACAR, DEFENDER, ESPECIAL, CURAR = 0, 1, 2, 3
N_ACCIONES = 4
NOMBRES_ACCION = {ATACAR: "Atacar", DEFENDER: "Defender", ESPECIAL: "Especial", CURAR: "Curar"}

# --- enemigos de la mazmorra, en orden de dificultad creciente ---
ENEMIGOS = [
    {"tipo": "slime",     "nombre": "Slime",     "hp": 18, "ataque": 3, "xp": 10},
    {"tipo": "goblin",    "nombre": "Goblin",    "hp": 25, "ataque": 5, "xp": 16},
    {"tipo": "esqueleto", "nombre": "Esqueleto", "hp": 32, "ataque": 6, "xp": 22},
    {"tipo": "orco",      "nombre": "Orco",      "hp": 40, "ataque": 8, "xp": 30},
    {"tipo": "wraith",    "nombre": "Wraith",    "hp": 48, "ataque": 10, "xp": 38},
    {"tipo": "dragon",    "nombre": "Dragon (Jefe)", "hp": 80, "ataque": 13, "xp": 100},
]
N_SALAS = len(ENEMIGOS)

MAX_TURNOS_POR_SALA = 40
POCIONES_INICIALES = 3

# stats base de un heroe nivel 1 (se reutilizan en el modo duelo humano vs agente)
HEROE_HP_MAX = 40
HEROE_MANA_MAX = 10
HEROE_ATAQUE = 7
HEROE_DEFENSA = 2

# xp acumulada necesaria para pasar al siguiente nivel (indice 0 = de nivel 1 a 2, etc.)
LEVEL_THRESHOLDS = [20, 45, 75, 110, 150, 200]

# --- sistema de estados: Atacar es fisico (puede provocar Sangrado),
# Especial es magico (puede provocar Veneno o Aturdimiento) ---
PROB_SANGRADO = 0.22       # chance de Atacar (fisico) al golpear
PROB_SANGRADO_ENEMIGO = 0.15
PROB_VENENO = 0.22         # chance de Especial (magico) al golpear
PROB_ATURDIR = 0.12        # chance adicional de Especial (magico)
DURACION_SANGRADO = 3
DURACION_VENENO = 3
DANO_SANGRADO_FRAC = 0.05  # % del HP maximo de la VICTIMA, por turno
DANO_VENENO_FRAC = 0.06


def bucket(valor, maximo, n_buckets):
    """Discretiza un valor continuo [0, maximo] en n_buckets casillas (para la tabla Q)."""
    if maximo <= 0:
        return 0
    frac = max(0.0, min(0.999, valor / maximo))
    return int(frac * n_buckets)


class Environment:
    """Implementa la logica del juego (mazmorra por turnos), controla daño/curaciones
    y recompensas, y dibuja el frame."""

    def __init__(self, rng=None):
        self.rng = rng or np.random.default_rng()
        self.reset()

    # ---------------- ciclo de vida del episodio (una corrida completa de mazmorra) ----------------

    def reset(self):
        self.nivel = 1
        self.xp_total = 0
        self.hp_max = HEROE_HP_MAX
        self.hp = self.hp_max
        self.mana_max = HEROE_MANA_MAX
        self.mana = self.mana_max
        self.ataque = HEROE_ATAQUE
        self.defensa_base = HEROE_DEFENSA
        self.pociones = POCIONES_INICIALES
        self.defendiendo = False
        self.ultimo_dano_enemigo = 0
        self.ultimo_dano_heroe = 0

        # estados alterados (turnos restantes; 0 = sin efecto)
        self.heroe_sangrado = 0
        self.heroe_veneno = 0
        self.heroe_aturdido = False
        self.enemigo_sangrado = 0
        self.enemigo_veneno = 0
        self.enemigo_aturdido = False
        self.ultimo_tick_heroe = 0
        self.ultimo_tick_enemigo = 0

        self.sala_idx = 0
        self.turno_en_sala = 0
        self.dungeon_terminada = False
        self.victoria_total = False
        self.log = "El heroe entra a la mazmorra..."
        self._cargar_enemigo_actual()
        return self.get_state()

    def _cargar_enemigo_actual(self):
        datos = ENEMIGOS[self.sala_idx]
        self.enemigo_tipo = datos["tipo"]
        self.enemigo_nombre = datos["nombre"]
        self.enemigo_hp_max = datos["hp"]
        self.enemigo_hp = datos["hp"]
        self.enemigo_ataque = datos["ataque"]
        self.enemigo_xp = datos["xp"]
        self.turno_en_sala = 0
        self.enemigo_sangrado = 0
        self.enemigo_veneno = 0
        self.enemigo_aturdido = False

    def get_state(self):
        """Estado discreto para la tabla Q: (sala, hp_heroe, hp_enemigo, mana, pociones).

        Los valores continuos (HP, mana) se agrupan en pocas casillas ("buckets")
        para que la tabla Q sea pequeña y el agente generalice: 40 y 41 de HP
        son "casi lo mismo". Combinaciones posibles: 6 salas x 5 x 5 x 3 x 4 = 1800
        (en el entrenamiento solo aparecen unas 560)."""
        return (
            self.sala_idx,
            bucket(self.hp, self.hp_max, 5),
            bucket(self.enemigo_hp, self.enemigo_hp_max, 5),
            bucket(self.mana, self.mana_max, 3),
            min(self.pociones, 3),
        )

    # ---------------- un turno de combate ----------------

    def _avanzar_enemigo_derrotado(self, recompensa):
        recompensa += 6.0
        self._ganar_experiencia(self.enemigo_xp)
        self.log += f" ¡Derrotaste a {self.enemigo_nombre}!"
        self.sala_idx += 1
        if self.sala_idx >= N_SALAS:
            self.dungeon_terminada = True
            self.victoria_total = True
            recompensa += 20.0
            self.log += " ¡Despejaste toda la mazmorra!"
        else:
            self._cargar_enemigo_actual()
        return recompensa

    def step(self, accion):
        """Ejecuta UN turno con la accion elegida y devuelve (estado, recompensa, terminado).

        FUNCION DE RECOMPENSA (lo que el agente intenta maximizar):
          -0.02   por cada turno (premia terminar rapido)
          +0.15   por cada punto de daño que hace al enemigo (incluye sangrado/veneno)
          -0.10   por cada punto de daño que recibe
          +0.10   por cada HP curado con pocion (-0.3 si se desperdicia con la vida casi llena)
          -0.5    si intenta Especial sin mana o Curar sin pociones (accion invalida)
          +6      al derrotar a un enemigo
          +20     al despejar toda la mazmorra (victoria)
          -10     al morir
          -5      si un combate dura mas de 40 turnos (evita bucles eternos)
        El enemigo en este entorno NO aprende: sigue una regla simple (ataca siempre).
        """
        if self.dungeon_terminada:
            raise RuntimeError("La mazmorra ya termino, llama a reset().")

        recompensa = -0.02  # pequeño costo por turno: incentiva eficiencia
        self.defendiendo = False
        self.ultimo_dano_enemigo = 0
        self.ultimo_dano_heroe = 0
        self.ultimo_tick_heroe = 0
        self.ultimo_tick_enemigo = 0
        mensajes = []

        # --- estados (sangrado/veneno) aplicados al INICIO del turno ---
        if self.heroe_sangrado > 0:
            dmg = max(1, int(self.hp_max * DANO_SANGRADO_FRAC))
            self.hp -= dmg
            self.ultimo_tick_heroe = dmg
            recompensa -= 0.1 * dmg
            self.heroe_sangrado -= 1
            mensajes.append(f"Sangras: -{dmg} HP.")
        if self.heroe_veneno > 0:
            dmg = max(1, int(self.hp_max * DANO_VENENO_FRAC))
            self.hp -= dmg
            self.ultimo_tick_heroe = dmg
            recompensa -= 0.1 * dmg
            self.heroe_veneno -= 1
            mensajes.append(f"El veneno te quita {dmg} HP.")
        if self.enemigo_sangrado > 0:
            dmg = max(1, int(self.enemigo_hp_max * DANO_SANGRADO_FRAC))
            self.enemigo_hp -= dmg
            self.ultimo_tick_enemigo = dmg
            recompensa += 0.15 * dmg
            self.enemigo_sangrado -= 1
            mensajes.append(f"{self.enemigo_nombre} sangra: -{dmg} HP.")
        if self.enemigo_veneno > 0:
            dmg = max(1, int(self.enemigo_hp_max * DANO_VENENO_FRAC))
            self.enemigo_hp -= dmg
            self.ultimo_tick_enemigo = dmg
            recompensa += 0.15 * dmg
            self.enemigo_veneno -= 1
            mensajes.append(f"El veneno daña a {self.enemigo_nombre}: -{dmg} HP.")

        if self.hp <= 0:
            self.hp = 0
            self.dungeon_terminada = True
            recompensa -= 10.0
            self.log = " ".join(mensajes) + " Mueres por los efectos de estado."
            return self.get_state(), recompensa, self.dungeon_terminada
        if self.enemigo_hp <= 0:
            self.log = " ".join(mensajes)
            recompensa = self._avanzar_enemigo_derrotado(recompensa)
            return self.get_state(), recompensa, self.dungeon_terminada

        # --- accion del heroe (si no esta aturdido) ---
        if self.heroe_aturdido:
            self.heroe_aturdido = False
            mensajes.append("¡Estas aturdido y no puedes actuar!")
        elif accion == ATACAR:
            dano = max(1, int(self.rng.normal(self.ataque, 1.5)))
            self.enemigo_hp -= dano
            self.ultimo_dano_enemigo = dano
            recompensa += 0.15 * dano
            mensajes.append(f"Atacas a {self.enemigo_nombre} por {dano} de daño.")
            if self.rng.random() < PROB_SANGRADO:
                self.enemigo_sangrado = DURACION_SANGRADO
                mensajes.append(f"¡{self.enemigo_nombre} queda Sangrando!")
        elif accion == DEFENDER:
            self.defendiendo = True
            mensajes.append("Te pones en guardia (daño reducido este turno).")
        elif accion == ESPECIAL:
            if self.mana >= 4:
                self.mana -= 4
                dano = max(2, int(self.rng.normal(self.ataque * 2.1, 2.0)))
                self.enemigo_hp -= dano
                self.ultimo_dano_enemigo = dano
                recompensa += 0.15 * dano
                mensajes.append(f"¡Golpe especial! {dano} de daño a {self.enemigo_nombre}.")
                if self.rng.random() < PROB_VENENO:
                    self.enemigo_veneno = DURACION_VENENO
                    mensajes.append(f"¡{self.enemigo_nombre} queda Envenenado!")
                if self.rng.random() < PROB_ATURDIR:
                    self.enemigo_aturdido = True
                    mensajes.append(f"¡{self.enemigo_nombre} queda Aturdido!")
            else:
                recompensa -= 0.5
                mensajes.append("No tienes mana suficiente para el especial.")
        elif accion == CURAR:
            if self.pociones > 0:
                self.pociones -= 1
                curado = int(self.hp_max * 0.4)
                hp_antes = self.hp
                self.hp = min(self.hp_max, self.hp + curado)
                ganancia = self.hp - hp_antes
                # curar con la vida casi llena desperdicia el recurso -> poca/ninguna recompensa
                recompensa += 0.1 * ganancia - (0.3 if ganancia < curado * 0.3 else 0)
                mensajes.append(f"Bebes una poción y recuperas {ganancia} HP.")
            else:
                recompensa -= 0.5
                mensajes.append("No te quedan pociones.")

        # mana regenera un poco cada turno
        self.mana = min(self.mana_max, self.mana + 1)

        # --- enemigo derrotado por la accion del heroe ---
        if self.enemigo_hp <= 0:
            self.log = " ".join(mensajes)
            recompensa = self._avanzar_enemigo_derrotado(recompensa)
            return self.get_state(), recompensa, self.dungeon_terminada

        # --- turno del enemigo (logica simple basada en reglas), si no esta aturdido ---
        if self.enemigo_aturdido:
            self.enemigo_aturdido = False
            mensajes.append(f"¡{self.enemigo_nombre} esta aturdido y no ataca!")
        else:
            dano_enemigo = max(1, int(self.rng.normal(self.enemigo_ataque, 1.2)))
            if self.defendiendo:
                dano_enemigo = max(0, dano_enemigo - self.defensa_base * 2)
            else:
                dano_enemigo = max(0, dano_enemigo - self.defensa_base)
            self.hp -= dano_enemigo
            self.ultimo_dano_heroe = dano_enemigo
            recompensa -= 0.1 * dano_enemigo
            if dano_enemigo > 0 and self.rng.random() < PROB_SANGRADO_ENEMIGO:
                self.heroe_sangrado = DURACION_SANGRADO
                mensajes.append("¡Quedas Sangrando!")

        self.log = " ".join(mensajes)
        self.turno_en_sala += 1

        if self.hp <= 0:
            self.hp = 0
            self.dungeon_terminada = True
            recompensa -= 10.0
            self.log += f" {self.enemigo_nombre} te derrota. Fin de la partida."
        elif self.turno_en_sala >= MAX_TURNOS_POR_SALA:
            self.dungeon_terminada = True
            recompensa -= 5.0
            self.log += " Combate demasiado largo: la mazmorra se da por perdida."

        return self.get_state(), recompensa, self.dungeon_terminada

    def _ganar_experiencia(self, xp):
        self.xp_total += xp
        subio = False
        while self.nivel - 1 < len(LEVEL_THRESHOLDS) and self.xp_total >= LEVEL_THRESHOLDS[self.nivel - 1]:
            self.nivel += 1
            self.hp_max += 6
            self.mana_max += 2
            self.ataque += 1
            self.hp = min(self.hp_max, self.hp + int(self.hp_max * 0.3))
            self.mana = self.mana_max
            subio = True
        if subio:
            self.log += f" ¡Subes a nivel {self.nivel}!"

    # ---------------- render ----------------

    def draw(self, ax, frame_t=0.0, atacando_heroe=0.0, atacando_enemigo=0.0,
             golpe_heroe=0.0, golpe_enemigo=0.0, magia_heroe=0.0, magia_enemigo=0.0):
        ax.clear()
        ancho, alto = 10, 10
        dibujar_fondo_mazmorra(ax, ancho, alto, self.sala_idx)

        bob_heroe = 0.08 * np.sin(frame_t * 2.2)
        bob_enemigo = 0.08 * np.sin(frame_t * 2.0 + 1.0)
        # pequeña sacudida al recibir un golpe
        if golpe_heroe > 0:
            bob_heroe += 0.05 * golpe_heroe * np.sin(frame_t * 45)
        if golpe_enemigo > 0:
            bob_enemigo += 0.05 * golpe_enemigo * np.sin(frame_t * 45)

        px_heroe, py_heroe = ancho * 0.26, alto * 0.42
        px_enemigo, py_enemigo = ancho * 0.74, alto * 0.42

        # el ataque fisico (Atacar) hace lunge con espada; el magico (Especial) no se
        # mueve del sitio, en vez de eso invoca un orbe/aura magica
        dibujar_heroe(ax, px_heroe, py_heroe, escala=2.1, bob=bob_heroe,
                      atacando=atacando_heroe, flip=False)
        dibujar_monstruo(ax, self.enemigo_tipo, px_enemigo, py_enemigo,
                          escala=2.1, bob=bob_enemigo, atacando=atacando_enemigo, flip=True)

        if magia_heroe > 0:
            dibujar_efecto_magico(ax, px_heroe + 0.5, py_heroe + 0.15, intensidad=magia_heroe)
        if magia_enemigo > 0:
            dibujar_efecto_magico(ax, px_enemigo - 0.5, py_enemigo + 0.15, intensidad=magia_enemigo)

        if golpe_heroe > 0:
            dibujar_impacto(ax, ancho * 0.26, alto * 0.5, intensidad=golpe_heroe, escala=1.1)
        if golpe_enemigo > 0:
            dibujar_impacto(ax, ancho * 0.74, alto * 0.5, intensidad=golpe_enemigo, escala=1.1)

        # iconos de estados alterados (claramente arriba de la cabeza de cada personaje)
        if self.heroe_sangrado > 0:
            dibujar_estado_sangrado(ax, px_heroe - 0.15, py_heroe + 1.15, t=frame_t)
        if self.heroe_veneno > 0:
            dibujar_estado_veneno(ax, px_heroe + 0.15, py_heroe + 1.15, t=frame_t)
        if self.heroe_aturdido:
            dibujar_estado_aturdido(ax, px_heroe, py_heroe + 1.3, t=frame_t)
        if self.enemigo_sangrado > 0:
            dibujar_estado_sangrado(ax, px_enemigo - 0.15, py_enemigo + 1.15, t=frame_t)
        if self.enemigo_veneno > 0:
            dibujar_estado_veneno(ax, px_enemigo + 0.15, py_enemigo + 1.15, t=frame_t)
        if self.enemigo_aturdido:
            dibujar_estado_aturdido(ax, px_enemigo, py_enemigo + 1.3, t=frame_t)

        # barras de HP
        dibujar_barra_hp(ax, ancho * 0.08, alto * 0.93, ancho * 0.35, alto * 0.035,
                          self.hp / self.hp_max, color_lleno="#3ddc55")
        dibujar_barra_hp(ax, ancho * 0.57, alto * 0.93, ancho * 0.35, alto * 0.035,
                          self.enemigo_hp / self.enemigo_hp_max, color_lleno="#e74c3c")

        ax.text(ancho * 0.08, alto * 0.97, f"Heroe Nv.{self.nivel}  HP {max(0,self.hp)}/{self.hp_max}  "
                                            f"Mana {self.mana}/{self.mana_max}  Pociones {self.pociones}",
                color="white", fontsize=8, ha="left", va="bottom")
        ax.text(ancho * 0.92, alto * 0.97, f"{self.enemigo_nombre}  HP {max(0,self.enemigo_hp)}/{self.enemigo_hp_max}",
                color="white", fontsize=8, ha="right", va="bottom")

        ax.text(ancho * 0.5, alto * 0.05, f"Sala {self.sala_idx + 1}/{N_SALAS}",
                color="#ffd27f", fontsize=9, ha="center", va="bottom", weight="bold")
        ax.text(ancho * 0.5, alto * 0.78, self.log, color="#f1f1f1", fontsize=9,
                ha="center", va="center", wrap=True,
                bbox=dict(boxstyle="round", facecolor="#120b1a", edgecolor="#5a4a73", alpha=0.85))

        ax.figure.patch.set_facecolor("#1b1424")
