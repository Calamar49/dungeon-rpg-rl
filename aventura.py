"""
Modo Aventura: mazmorra INFINITA, jugable con menus de botones (sin consola),
con seleccion de clase de personaje antes de empezar.

- Eliges tu clase (Guerrero / Mago / Picaro): cada una se especializa en un
  tipo de ataque y tiene potenciadores pasivos distintos (ver ataques.py).
- Al elegir "Atacar" o "Especial" se abre un submenu con los ataques
  especificos disponibles para tu clase (cada uno con su propio texto,
  animacion y probabilidad de provocar Sangrado/Veneno/Aturdido).
- El enemigo decide su accion con SU PROPIA tabla Q (train_enemigo.py), entrenada por Aprendizaje por
  Refuerzo contra jugadores simulados: observa tus ultimas jugadas, sigue aprendiendo en la partida, y su
  turno se resuelve y se anima en el MISMO turno que el tuyo (simultaneo).
- Al derrotar un enemigo subes de piso; la mazmorra continua para siempre,
  cada vez mas dificil. El marcador final es "hasta que piso llegaste".

Uso:
    py -3.10 aventura.py
"""
import os
import time

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.widgets import Button

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RUTA_Q_ENEMIGO = os.path.join(BASE_DIR, "q_table_enemigo.pkl")  # cerebro del ENEMIGO (lo genera train_enemigo.py)

from ataques import CLASES, ATAQUES_FISICOS, ATAQUES_MAGICOS, TODOS_LOS_ATAQUES
from environment import (ATACAR, DEFENDER, ESPECIAL, CURAR, bucket,
                          DURACION_SANGRADO, DURACION_VENENO,
                          DANO_SANGRADO_FRAC, DANO_VENENO_FRAC)
from sprites import (dibujar_heroe, dibujar_monstruo, dibujar_barra_hp, dibujar_fondo_mazmorra,
                      dibujar_impacto, dibujar_efecto_magico, dibujar_estado_sangrado,
                      dibujar_estado_veneno, dibujar_estado_aturdido)
from agent import Agente

# --- cerebro del enemigo (aprendizaje por refuerzo) ---
# Acciones que puede elegir el enemigo en su turno:
E_ATACAR, E_DEFENDER, E_EMBESTIDA = 0, 1, 2
N_ACCIONES_ENEMIGO = 3
NOMBRES_ACCION_ENEMIGO = ["Ataca", "Se defiende", "Embiste"]
EMBESTIDA_MULT = 1.6         # la embestida pega 60% mas fuerte...
EMBESTIDA_EXPUESTO = 1.25    # ...pero deja al enemigo expuesto: recibe 25% mas de daño ese turno
DEFENSA_ENEMIGO_MULT = 0.5   # defenderse reduce a la mitad el daño que recibe
EPS_JUEGO = 0.05             # en partida casi siempre explota lo aprendido (5% de variacion)
ALPHA_JUEGO = 0.10           # velocidad con la que se adapta A TI durante la partida
APRENDE_EN_JUEGO = True      # si True, el enemigo sigue aprendiendo de tus jugadas mientras juegas

try:
    import musica
    _MUSICA_OK = True
except Exception:
    _MUSICA_OK = False

MONSTRUOS_CICLO = ["slime", "goblin", "esqueleto", "orco", "wraith", "dragon"]
STATS_BASE_MONSTRUO = {
    "slime": (18, 3), "goblin": (25, 5), "esqueleto": (30, 5),
    "orco": (36, 7), "wraith": (40, 8), "dragon": (52, 10),
}
HP_BASE, MANA_BASE, ATAQUE_BASE, DEFENSA_BASE = 40, 10, 7, 2

# --- parametros de equilibrio (ajustables) ---
ESCALA_ENEMIGO = 0.19        # cuanto crece el HP del enemigo por cada piso
ESCALA_ATAQUE_ENEMIGO = 0.105 # cuanto crece el ataque del enemigo por cada piso
MULT_ATAQUE_ENEMIGO = 0.85   # multiplicador general del ataque de los monstruos
DESCANSO_HP_FRAC = 1.0       # % del HP maximo (1.0 = salud completa) que recuperas al pasar de piso
DESCANSO_MANA_FRAC = 0.50    # % del mana maximo que recuperas al pasar de piso
POCION_CADA_PISOS = 1        # ganas 1 pocion cada tantos pisos (1 = una por piso superado)
RECARGA_ATURDIR = 2          # turnos hasta poder repetir un ataque aturdidor (2 = bloqueado 1 turno)
SANGRADO_FRAC_ATAQUE = 0.30  # sangrado al enemigo: % de TU ataque por turno (fijo, no escala con su HP)
VENENO_FRAC_ATAQUE = 0.35    # veneno al enemigo: % de TU ataque por turno


def generar_enemigo(piso):
    """Genera un enemigo procedural para la mazmorra infinita: el tipo rota en
    ciclo y las estadisticas escalan sin limite con el numero de piso."""
    tipo = MONSTRUOS_CICLO[(piso - 1) % len(MONSTRUOS_CICLO)]
    vuelta = (piso - 1) // len(MONSTRUOS_CICLO)
    hp_base, atk_base = STATS_BASE_MONSTRUO[tipo]
    escala = 1 + ESCALA_ENEMIGO * (piso - 1)
    escala_atk = 1 + ESCALA_ATAQUE_ENEMIGO * (piso - 1)
    hp = max(5, int(hp_base * escala))
    return {
        "tipo": tipo,
        "nombre": tipo.capitalize() + (f" (Nv.{vuelta + 1})" if vuelta > 0 else ""),
        "hp": hp, "hp_max": hp,
        "ataque": max(1, int(atk_base * MULT_ATAQUE_ENEMIGO * escala_atk)),
        "mana": 0, "mana_max": 0, "pociones": 0,
        "sangrado": 0, "veneno": 0, "aturdido": False, "defendiendo": False,
        "sangrado_dano": 1, "veneno_dano": 1,  # dano fijo por turno, lo fija quien lo provoca
    }


class Personaje:
    def __init__(self, clase_id):
        clase = CLASES[clase_id]
        self.clase_id = clase_id
        self.clase = clase
        self.hp_max = int(HP_BASE * clase["hp_mult"])
        self.hp = self.hp_max
        self.mana_max = int(MANA_BASE * clase["mana_mult"])
        self.mana = self.mana_max
        self.ataque = round(ATAQUE_BASE * clase["ataque_mult"])
        self.defensa = round(DEFENSA_BASE * clase["defensa_mult"])
        self.prob_critico = clase["prob_critico"]
        self.pociones = 3
        self.sangrado = 0
        self.veneno = 0
        self.aturdido = False
        self.defendiendo = False
        self.recarga = {}  # id de ataque -> turnos restantes hasta poder usarlo de nuevo

    def en_recarga(self, move):
        return self.recarga.get(move["id"], 0) > 0


class Aventura:
    def __init__(self, agente=None):
        self.rng = np.random.default_rng()
        if agente is None:
            agente = Agente(n_acciones=N_ACCIONES_ENEMIGO, alpha=ALPHA_JUEGO, epsilon=EPS_JUEGO)
            if os.path.exists(RUTA_Q_ENEMIGO):
                agente.cargar(RUTA_Q_ENEMIGO)
        self.agente = agente
        self.hist_j = [0, 0]  # ultimas 2 acciones del jugador (el enemigo "observa tus patrones")
        self.jugador = None
        self.piso = 1
        self.enemigo = None
        self.log = ""
        self.estado = "seleccion_clase"  # seleccion_clase | menu | sub_fisico | sub_magico | piso_limpio | fin
        # info de animacion del ultimo turno
        self.anim = {}

    # ---------------- flujo de piso ----------------

    def elegir_clase(self, clase_id):
        self.jugador = Personaje(clase_id)
        self.piso = 1
        self.enemigo = generar_enemigo(self.piso)
        self.hist_j = [0, 0]
        self.log = f"Entras a la mazmorra infinita como {self.jugador.clase['nombre']}."
        self.estado = "menu"

    def _siguiente_piso(self):
        self.piso += 1
        j = self.jugador
        # breve descanso entre pisos para que una corrida infinita sea sostenible
        hp0, mp0 = j.hp, j.mana
        j.hp = min(j.hp_max, j.hp + int(j.hp_max * DESCANSO_HP_FRAC))
        j.mana = min(j.mana_max, j.mana + int(j.mana_max * DESCANSO_MANA_FRAC))
        extra = ""
        if self.piso % POCION_CADA_PISOS == 0:
            j.pociones += 1
            extra = " Encuentras una poción."
        # los estados y recargas no se arrastran de un piso al siguiente
        j.sangrado = j.veneno = 0
        j.aturdido = False
        j.recarga = {}
        self.enemigo = generar_enemigo(self.piso)
        self.hist_j = [0, 0]
        self.log = (f"Piso {self.piso}. Descansas: +{j.hp - hp0} HP, +{j.mana - mp0} MP.{extra}")
        self.estado = "menu"

    # ---------------- estado para el agente (RL) ----------------

    def _estado_enemigo(self):
        """Lo que el enemigo 've': su vida, tu vida y TUS DOS ULTIMAS ACCIONES
        (0 nada/aturdido, 1 atacar, 2 defender, 3 especial, 4 curar). Con eso puede
        aprender patrones tuyos, p. ej. 'despues de curarse siempre ataca'."""
        return (
            bucket(self.enemigo["hp"], self.enemigo["hp_max"], 4),
            bucket(self.jugador.hp, self.jugador.hp_max, 4),
            self.hist_j[0], self.hist_j[1],
        )

    def _accion_enemigo(self):
        return self.agente.decidir_accion(self._estado_enemigo())

    def _recompensa_enemigo(self, dano_hecho, dano_recibido):
        """Recompensa del enemigo: premia dañarte y ganar, castiga recibir daño y perder."""
        r = -0.02 + 0.15 * dano_hecho - 0.10 * dano_recibido
        if self.jugador.hp <= 0:
            r += 8.0
        if self.enemigo["hp"] <= 0:
            r -= 8.0
        return r

    # ---------------- resolver un turno completo ----------------

    def _tick_estados(self):
        mensajes = []
        j, e = self.jugador, self.enemigo
        if j.sangrado > 0:
            d = max(1, int(j.hp_max * DANO_SANGRADO_FRAC))
            j.hp = max(0, j.hp - d); j.sangrado -= 1
            mensajes.append(f"Sangras: -{d} HP.")
        if j.veneno > 0:
            d = max(1, int(j.hp_max * DANO_VENENO_FRAC))
            j.hp = max(0, j.hp - d); j.veneno -= 1
            mensajes.append(f"El veneno te quita {d} HP.")
        if e["sangrado"] > 0:
            d = e["sangrado_dano"]  # fijo: no crece con el HP del enemigo
            e["hp"] = max(0, e["hp"] - d); e["sangrado"] -= 1
            mensajes.append(f"{e['nombre']} sangra: -{d} HP.")
        if e["veneno"] > 0:
            d = e["veneno_dano"]
            e["hp"] = max(0, e["hp"] - d); e["veneno"] -= 1
            mensajes.append(f"El veneno daña a {e['nombre']}: -{d} HP.")
        return mensajes

    def _calcular_dano(self, atacante_ataque, move, prob_critico):
        base = atacante_ataque * move["dano_mult"]
        dano = max(1, int(self.rng.normal(base, max(0.6, base * 0.18))))
        crit = self.rng.random() < prob_critico
        if crit:
            dano = int(dano * 1.8)
        return dano, crit

    def jugar_turno(self, accion_jugador, move_jugador=None):
        """accion_jugador: ATACAR/DEFENDER/ESPECIAL/CURAR. move_jugador: dict del catalogo
        de ataques.py cuando accion_jugador es ATACAR o ESPECIAL."""
        j, e = self.jugador, self.enemigo
        mensajes = self._tick_estados()
        self.anim = dict(fisico_j=False, magico_j=False, fisico_e=False, magico_e=False,
                          golpe_j=False, golpe_e=False, nombre_mov_j="", nombre_mov_e="")

        if j.hp <= 0 or e["hp"] <= 0:
            self.log = "  ".join(mensajes)
            self._revisar_fin()
            return

        estado_prev = self._estado_enemigo()
        accion_enemigo = self._accion_enemigo()
        # el enemigo usa un ataque "generico" de su tipo (los monstruos no eligen moves especificos)
        move_enemigo = ATAQUES_FISICOS["golpe"]

        j.defendiendo = False
        e["defendiendo"] = False
        aturdido_j, aturdido_e = j.aturdido, e["aturdido"]
        dano_j = dano_e = 0
        crit_j = crit_e = False

        # --- accion del jugador ---
        if j.aturdido:
            j.aturdido = False
            mensajes.append("¡Estas aturdido y no puedes actuar!")
        elif accion_jugador == DEFENDER:
            j.defendiendo = True
            c = j.clase
            if c["def_reduccion"] > 0 and c["def_evasion"] > 0:
                mensajes.append("Te pones en guardia: menos daño y chance de esquivar.")
            elif c["def_evasion"] > 0:
                mensajes.append("Te preparas para esquivar el próximo golpe.")
            else:
                mensajes.append("Te cubres con el escudo: recibirás la mitad del daño.")
        elif accion_jugador == CURAR:
            if j.pociones > 0:
                j.pociones -= 1
                curado = int(j.hp_max * 0.4)
                antes = j.hp
                j.hp = min(j.hp_max, j.hp + curado)
                mensajes.append(f"Bebes una poción y recuperas {j.hp - antes} HP.")
            else:
                mensajes.append("No te quedan pociones.")
        elif accion_jugador in (ATACAR, ESPECIAL) and move_jugador is not None:
            if j.en_recarga(move_jugador):
                mensajes.append(f"{move_jugador['nombre']} aún se está recargando.")
            elif move_jugador["mana"] > 0 and j.mana < move_jugador["mana"]:
                mensajes.append(f"No tienes mana para {move_jugador['nombre']}.")
            else:
                j.mana -= move_jugador["mana"]
                if move_jugador.get("prob_aturdir", 0) > 0:
                    j.recarga[move_jugador["id"]] = RECARGA_ATURDIR
                dano_j, crit_j = self._calcular_dano(j.ataque, move_jugador, j.prob_critico)
                self.anim["fisico_j"] = move_jugador["tipo"] == "fisico"
                self.anim["magico_j"] = move_jugador["tipo"] == "magico"
                self.anim["nombre_mov_j"] = move_jugador["nombre"]
                txt = f"Usas {move_jugador['nombre']}: {dano_j} de daño" + (" ¡CRÍTICO!" if crit_j else "") + "."
                mensajes.append(txt)

        # --- accion del enemigo (simultanea: se resuelve en el mismo turno) ---
        if e["aturdido"]:
            e["aturdido"] = False
            mensajes.append(f"{e['nombre']} esta aturdido y no actua.")
        elif accion_enemigo == E_DEFENDER:
            e["defendiendo"] = True
            mensajes.append(f"{e['nombre']} se pone en guardia.")
        else:
            dano_e, crit_e = self._calcular_dano(e["ataque"], move_enemigo, 0.08)
            self.anim["fisico_e"] = True
            if accion_enemigo == E_EMBESTIDA:
                dano_e = int(dano_e * EMBESTIDA_MULT)
                e["expuesto"] = True
                self.anim["nombre_mov_e"] = "Embiste"
                mensajes.append(f"{e['nombre']} embiste: {dano_e} de daño" + (" ¡CRÍTICO!" if crit_e else "") + ".")
            else:
                self.anim["nombre_mov_e"] = "Ataca"
                mensajes.append(f"{e['nombre']} ataca: {dano_e} de daño" + (" ¡CRÍTICO!" if crit_e else "") + ".")

        # --- mitigacion por defensa ---
        if e["defendiendo"]:
            dano_j = int(dano_j * DEFENSA_ENEMIGO_MULT)
        elif e.pop("expuesto", False):
            dano_j = int(dano_j * EMBESTIDA_EXPUESTO)
        dano_e = max(0, dano_e - j.defensa)
        if j.defendiendo and dano_e > 0:
            # Defender depende de la clase: reduccion % de daño y/o chance de esquivar
            if self.rng.random() < j.clase["def_evasion"]:
                dano_e = 0
                mensajes.append("¡Esquivas el ataque!")
            else:
                dano_e = int(dano_e * (1 - j.clase["def_reduccion"]))

        e["hp"] = max(0, e["hp"] - dano_j)
        j.hp = max(0, j.hp - dano_e)
        self.anim["golpe_j"] = dano_e > 0
        self.anim["golpe_e"] = dano_j > 0

        # --- estados provocados ---
        if dano_j > 0 and move_jugador is not None:
            if self.rng.random() < move_jugador.get("prob_sangrado", 0):
                e["sangrado"] = DURACION_SANGRADO
                e["sangrado_dano"] = max(1, round(j.ataque * SANGRADO_FRAC_ATAQUE))
                mensajes.append(f"¡{e['nombre']} queda Sangrando!")
            if self.rng.random() < move_jugador.get("prob_veneno", 0):
                e["veneno"] = DURACION_VENENO
                e["veneno_dano"] = max(1, round(j.ataque * VENENO_FRAC_ATAQUE))
                mensajes.append(f"¡{e['nombre']} queda Envenenado!")
            if self.rng.random() < move_jugador.get("prob_aturdir", 0):
                e["aturdido"] = True
                mensajes.append(f"¡{e['nombre']} queda Aturdido!")
        if dano_e > 0 and self.rng.random() < 0.15:
            j.sangrado = DURACION_SANGRADO
            mensajes.append("¡Quedas Sangrando!")

        # --- el enemigo aprende de lo que acaba de pasar (aprendizaje por refuerzo) ---
        decidio = not (estado_prev is None or aturdido_e)
        self.hist_j = [self.hist_j[1], 0 if aturdido_j else {ATACAR: 1, DEFENDER: 2, ESPECIAL: 3, CURAR: 4}.get(accion_jugador, 0)]
        if APRENDE_EN_JUEGO and decidio:
            terminado = j.hp <= 0 or e["hp"] <= 0
            self.agente.actualizar(estado_prev, accion_enemigo, self._recompensa_enemigo(dano_e, dano_j),
                                   self._estado_enemigo(), terminado)

        j.mana = min(j.mana_max, j.mana + 1)
        # las recargas avanzan un turno (la recien usada queda bloqueada el turno siguiente)
        j.recarga = {k: v - 1 for k, v in j.recarga.items() if v - 1 > 0}
        self.log = "  ".join(mensajes)
        self._revisar_fin()

    def _revisar_fin(self):
        j, e = self.jugador, self.enemigo
        if j.hp <= 0:
            self.estado = "fin"
            self.log += f"   Caes en el piso {self.piso}."
        elif e["hp"] <= 0:
            self.estado = "piso_limpio"
            self.log += f"   ¡Derrotaste a {e['nombre']}! Piso {self.piso} superado."

    # ---------------- render ----------------

    def draw(self, ax, frame_t=0.0, atacando_j=0.0, atacando_e=0.0, magia_j=0.0,
             golpe_j=0.0, golpe_e=0.0):
        """Dibuja el estado actual. Los parametros de animacion (0.0-1.0) solo
        deben venir de InterfazAventura._animar mientras se reproduce un turno;
        en cualquier otro momento (menus, pantallas estaticas) se dejan en 0
        para que los muñecos se vean en reposo, nunca "congelados" a mitad de golpe."""
        ax.clear()
        ancho, alto = 10, 10
        dibujar_fondo_mazmorra(ax, ancho, alto)

        bob_j = 0.08 * np.sin(frame_t * 2.2) + (0.05 * np.sin(frame_t * 45) if golpe_j > 0 else 0)
        bob_e = 0.08 * np.sin(frame_t * 2.0 + 1.0) + (0.05 * np.sin(frame_t * 45) if golpe_e > 0 else 0)

        px_j, py_j = ancho * 0.26, alto * 0.42
        px_e, py_e = ancho * 0.74, alto * 0.42

        dibujar_heroe(ax, px_j, py_j, escala=2.1, bob=bob_j, atacando=atacando_j, flip=False)
        dibujar_monstruo(ax, self.enemigo["tipo"], px_e, py_e, escala=2.1, bob=bob_e,
                          atacando=atacando_e, flip=True)

        if magia_j > 0:
            dibujar_efecto_magico(ax, px_j + 0.5, py_j + 0.15, intensidad=magia_j)
        if golpe_j > 0:
            dibujar_impacto(ax, px_j, alto * 0.5, intensidad=golpe_j, escala=1.1)
        if golpe_e > 0:
            dibujar_impacto(ax, px_e, alto * 0.5, intensidad=golpe_e, escala=1.1)

        j, e = self.jugador, self.enemigo
        if j.sangrado > 0:
            dibujar_estado_sangrado(ax, px_j - 0.15, py_j + 1.15, t=frame_t)
        if j.veneno > 0:
            dibujar_estado_veneno(ax, px_j + 0.15, py_j + 1.15, t=frame_t)
        if j.aturdido:
            dibujar_estado_aturdido(ax, px_j, py_j + 1.3, t=frame_t)
        if e["sangrado"] > 0:
            dibujar_estado_sangrado(ax, px_e - 0.15, py_e + 1.15, t=frame_t)
        if e["veneno"] > 0:
            dibujar_estado_veneno(ax, px_e + 0.15, py_e + 1.15, t=frame_t)
        if e["aturdido"]:
            dibujar_estado_aturdido(ax, px_e, py_e + 1.3, t=frame_t)

        dibujar_barra_hp(ax, ancho * 0.08, alto * 0.93, ancho * 0.35, alto * 0.035,
                          j.hp / j.hp_max, color_lleno="#3ddc55")
        dibujar_barra_hp(ax, ancho * 0.57, alto * 0.93, ancho * 0.35, alto * 0.035,
                          e["hp"] / e["hp_max"], color_lleno="#e74c3c")

        ax.text(ancho * 0.08, alto * 0.97,
                f"{j.clase['nombre']}  HP {j.hp}/{j.hp_max}  MP {j.mana}/{j.mana_max}  Pot {j.pociones}",
                color="white", fontsize=7.5, ha="left", va="bottom")
        ax.text(ancho * 0.92, alto * 0.97, f"{e['nombre']}  HP {e['hp']}/{e['hp_max']}",
                color="white", fontsize=7.5, ha="right", va="bottom")
        ax.text(ancho * 0.5, alto * 0.05, f"Piso {self.piso}  (mazmorra infinita)",
                color="#ffd27f", fontsize=9, ha="center", va="bottom", weight="bold")
        ax.text(ancho * 0.5, alto * 0.70, self.log, color="#f1f1f1", fontsize=6.8,
                ha="center", va="center", wrap=True,
                bbox=dict(boxstyle="round", facecolor="#120b1a", edgecolor="#5a4a73", alpha=0.85))
        ax.figure.patch.set_facecolor("#1b1424")


# =========================== interfaz (botones) ===========================

class InterfazAventura:
    def __init__(self):
        self.juego = Aventura()
        self.fig = plt.figure(figsize=(7.2, 8.4))
        self.fig.patch.set_facecolor("#1b1424")
        self.ax = self.fig.add_axes([0.04, 0.22, 0.92, 0.75])
        self.botones = []  # lista de (Button, axes) activos, para poder limpiarlos
        self._mostrar_seleccion_clase()

    # ---------------- helpers de UI ----------------

    def _limpiar_botones(self):
        for boton, eje in self.botones:
            eje.remove()
        self.botones = []

    def _crear_boton(self, rect, texto, callback, color="#3a2a52", hover="#5a4a73"):
        eje = self.fig.add_axes(rect)
        boton = Button(eje, texto, color=color, hovercolor=hover)
        boton.label.set_color("white")
        boton.label.set_fontsize(9)
        boton.on_clicked(callback)
        self.botones.append((boton, eje))
        return boton

    def _redibujar(self):
        self.fig.canvas.draw_idle()

    # ---------------- pantalla: seleccion de clase ----------------

    def _mostrar_seleccion_clase(self):
        self._limpiar_botones()
        self.ax.clear()
        self.ax.set_xlim(0, 10)
        self.ax.set_ylim(0, 10)
        self.ax.set_xticks([]); self.ax.set_yticks([])
        self.ax.set_facecolor("#1b1424")
        self.ax.text(5, 9.3, "Elige tu clase", color="#ffd27f", fontsize=16, ha="center", weight="bold")

        y0 = 7.6
        for i, clase_id in enumerate(CLASES):
            clase = CLASES[clase_id]
            y = y0 - i * 2.5
            self.ax.text(5, y, clase["nombre"], color="white", fontsize=12, ha="center", weight="bold")
            self.ax.text(5, y - 0.55, clase["desc"], color="#d8cce8", fontsize=8, ha="center", va="top")

        anchos = 0.26
        xs = [0.09, 0.37, 0.65]
        for x, clase_id in zip(xs, CLASES):
            clase = CLASES[clase_id]
            self._crear_boton([x, 0.08, anchos, 0.07], f"Jugar como {clase['nombre']}",
                               lambda ev, cid=clase_id: self._elegir_clase(cid))
        self._redibujar()

    def _elegir_clase(self, clase_id):
        self.juego.elegir_clase(clase_id)
        if _MUSICA_OK:
            musica.iniciar_musica_fondo()
        self._mostrar_menu_principal()

    # ---------------- pantalla: menu principal de combate ----------------

    def _mostrar_menu_principal(self):
        self._limpiar_botones()
        self.juego.draw(self.ax)
        self._redibujar()

        j = self.juego.jugador
        tiene_magia = len(j.clase["magicos"]) > 0

        self._crear_boton([0.06, 0.09, 0.20, 0.07], "Atacar", lambda ev: self._abrir_submenu("fisico"))
        self._crear_boton([0.29, 0.09, 0.20, 0.07], "Defender", lambda ev: self._accion_directa(DEFENDER))
        b3 = self._crear_boton([0.52, 0.09, 0.20, 0.07], "Especial" if tiene_magia else "Especial (-)",
                                lambda ev: self._abrir_submenu("magico") if tiene_magia else None)
        if not tiene_magia:
            b3.color = "#2a2030"
        self._crear_boton([0.75, 0.09, 0.20, 0.07], "Curar", lambda ev: self._accion_directa(CURAR))

    def _abrir_submenu(self, tipo):
        self._limpiar_botones()
        j = self.juego.jugador
        ids = j.clase["fisicos"] if tipo == "fisico" else j.clase["magicos"]
        catalogo = ATAQUES_FISICOS if tipo == "fisico" else ATAQUES_MAGICOS

        self.ax.clear()
        self.ax.set_xlim(0, 10); self.ax.set_ylim(0, 10)
        self.ax.set_xticks([]); self.ax.set_yticks([])
        self.ax.set_facecolor("#1b1424")
        titulo = "Ataques fisicos" if tipo == "fisico" else "Hechizos"
        self.ax.text(5, 9.3, titulo, color="#ffd27f", fontsize=14, ha="center", weight="bold")

        y0 = 7.8
        for i, move_id in enumerate(ids):
            m = catalogo[move_id]
            y = y0 - i * 1.8
            costo = f"  (-{m['mana']} mana)" if m["mana"] > 0 else ""
            espera = j.recarga.get(m["id"], 0)
            if espera > 0:
                costo += f"  [recarga: {espera} turno]"
            self.ax.text(5, y, m["nombre"] + costo, color="#8a7f99" if espera > 0 else "white",
                         fontsize=11, ha="center", weight="bold")
            self.ax.text(5, y - 0.45, m["desc"], color="#d8cce8", fontsize=8, ha="center", va="top")
        self._redibujar()

        n = len(ids)
        alto_b = 0.07
        y_base = 0.09
        for i, move_id in enumerate(ids):
            m = catalogo[move_id]
            x = 0.06 + i * (0.88 / max(n, 1))
            if j.en_recarga(m):  # recargando: boton apagado, no se puede elegir
                self._crear_boton([x, y_base, 0.86 / max(n, 1) - 0.02, alto_b], m["nombre"],
                                   lambda ev: None, color="#2a2030", hover="#2a2030")
                continue
            self._crear_boton([x, y_base, 0.86 / max(n, 1) - 0.02, alto_b], m["nombre"],
                               lambda ev, mv=m, tp=tipo: self._ejecutar_ataque(mv, tp))
        self._crear_boton([0.75, 0.0, 0.20, 0.07], "Volver", lambda ev: self._mostrar_menu_principal())

    def _ejecutar_ataque(self, move, tipo):
        accion = ATACAR if tipo == "fisico" else ESPECIAL
        self._resolver(accion, move)

    def _accion_directa(self, accion):
        self._resolver(accion, None)

    def _resolver(self, accion, move):
        self._limpiar_botones()
        self.juego.jugar_turno(accion, move)
        self._animar()

        if self.juego.estado == "fin":
            self._mostrar_fin()
        elif self.juego.estado == "piso_limpio":
            self._mostrar_piso_limpio()
        else:
            self._mostrar_menu_principal()

    def _animar(self):
        """Reproduce la animacion del turno: el ataque del jugador se anima
        primero (golpe hacia ~0.35) y el del enemigo justo despues (~0.75),
        como dos acciones resueltas "al mismo tiempo" dentro de un turno.
        Cada intensidad sube y baja con el progreso -> nada se queda fijo."""
        a = self.juego.anim
        hace_fisico_j = bool(a.get("fisico_j"))
        hace_magico_j = bool(a.get("magico_j"))
        hace_fisico_e = bool(a.get("fisico_e"))
        hubo_golpe_j = bool(a.get("golpe_j"))  # el jugador recibe daño (golpe del enemigo)
        hubo_golpe_e = bool(a.get("golpe_e"))  # el enemigo recibe daño (golpe del jugador)

        pasos = 16
        for sub in range(pasos):
            progreso = sub / (pasos - 1)
            t = progreso * 6.0

            atacando_j = max(0.0, 1.0 - abs(progreso - 0.25) * 5) if hace_fisico_j else 0.0
            magia_j = max(0.0, 1.0 - abs(progreso - 0.30) * 4) if hace_magico_j else 0.0
            atacando_e = max(0.0, 1.0 - abs(progreso - 0.65) * 5) if hace_fisico_e else 0.0
            golpe_e = max(0.0, 1.0 - abs(progreso - 0.38) * 6) if hubo_golpe_e else 0.0
            golpe_j = max(0.0, 1.0 - abs(progreso - 0.75) * 6) if hubo_golpe_j else 0.0

            self.juego.draw(self.ax, frame_t=t, atacando_j=atacando_j, atacando_e=atacando_e,
                             magia_j=magia_j, golpe_j=golpe_j, golpe_e=golpe_e)
            self._refrescar(0.035)

        self.juego.draw(self.ax, frame_t=6.0)  # reposo: nada de animacion queda "pegada"
        self._refrescar(0.05)

    def _refrescar(self, segundos):
        """Dibuja y procesa eventos de la GUI SIN abrir un bucle de eventos
        anidado. _animar() se llama desde dentro del callback de un boton
        (p.ej. al pulsar Atacar), y usar plt.pause() ahi reentra el bucle de
        eventos de Tk -> los clics dejaban de registrarse a la primera y el
        boton "Continuar" necesitaba varios intentos para reaccionar."""
        self.fig.canvas.draw_idle()
        self.fig.canvas.flush_events()
        time.sleep(segundos)

    def _mostrar_piso_limpio(self):
        self._limpiar_botones()
        self._crear_boton([0.3, 0.09, 0.4, 0.08], f"Continuar al Piso {self.juego.piso + 1}",
                           lambda ev: self._continuar_piso())

    def _continuar_piso(self):
        self.juego._siguiente_piso()
        self._mostrar_menu_principal()

    def _mostrar_fin(self):
        self._limpiar_botones()
        if _MUSICA_OK:
            musica.detener_musica_fondo()
        self.ax.text(5, 4.5, f"Llegaste al piso {self.juego.piso}", color="#ffd27f",
                     fontsize=14, ha="center", weight="bold")
        self._redibujar()
        self._crear_boton([0.3, 0.09, 0.4, 0.08], "Jugar de nuevo", lambda ev: self._reiniciar())

    def _reiniciar(self):
        self.juego = Aventura()
        self._mostrar_seleccion_clase()


def jugar():
    InterfazAventura()
    plt.show()


if __name__ == "__main__":
    jugar()
