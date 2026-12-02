"""
Modo jugable: TU controlas un heroe y te enfrentas, en un duelo 1 vs 1,
contra el Agente ya entrenado (carga la misma tabla Q de q_table.pkl que
aprendio recorriendo la mazmorra). El agente decide sus acciones con la
MISMA politica que aprendio — es el mismo "cerebro", solo que ahora en vez
de pelear contra los monstruos de la mazmorra, pelea contra ti.

Incluye tipos de ataque (fisico/magico) con probabilidad de provocar estados
(Sangrado, Veneno, Aturdido), animaciones para cada uno, y musica de fondo
generada por codigo (sin descargar nada externo).

Uso:
    py -3.10 duelo.py
Controles (se piden por consola en cada turno):
    1 = Atacar (fisico)   2 = Defender   3 = Especial (magico, -4 mana)   4 = Curar (pocion)
"""
import os
import matplotlib.pyplot as plt
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RUTA_Q_TABLE = os.path.join(BASE_DIR, "q_table.pkl")

from environment import (ATACAR, DEFENDER, ESPECIAL, CURAR, NOMBRES_ACCION, bucket,
                          HEROE_HP_MAX, HEROE_MANA_MAX, HEROE_ATAQUE, HEROE_DEFENSA,
                          POCIONES_INICIALES, PROB_SANGRADO, PROB_VENENO, PROB_ATURDIR,
                          DURACION_SANGRADO, DURACION_VENENO, DANO_SANGRADO_FRAC, DANO_VENENO_FRAC)
from sprites import (dibujar_heroe, dibujar_barra_hp, dibujar_fondo_mazmorra, dibujar_impacto,
                      dibujar_efecto_magico, dibujar_estado_sangrado, dibujar_estado_veneno,
                      dibujar_estado_aturdido)
from agent import Agente

try:
    import musica
    _MUSICA_OK = True
except Exception:
    _MUSICA_OK = False


class Combatiente:
    def __init__(self, nombre):
        self.nombre = nombre
        self.hp_max = HEROE_HP_MAX
        self.hp = self.hp_max
        self.mana_max = HEROE_MANA_MAX
        self.mana = self.mana_max
        self.ataque = HEROE_ATAQUE
        self.defensa = HEROE_DEFENSA
        self.pociones = POCIONES_INICIALES
        self.defendiendo = False
        self.sangrado = 0
        self.veneno = 0
        self.aturdido = False


class Duelo:
    """Resuelve un duelo por turnos: Jugador (humano) vs Rival (Agente con Q-learning)."""

    def __init__(self):
        self.rng = np.random.default_rng()
        self.jugador = Combatiente("Tu")
        self.rival = Combatiente("Agente-IA")
        self.agente = Agente(epsilon=0.0)  # sin exploracion: juega lo mejor que aprendio
        self.agente.cargar(RUTA_Q_TABLE)
        self.log = "¡Comienza el duelo!"
        self.terminado = False
        self.ganador = None
        # flags para la animacion del ultimo turno resuelto
        self.golpe_jugador = 0.0
        self.golpe_rival = 0.0
        self.fue_fisico_jugador = False
        self.fue_magico_jugador = False
        self.fue_fisico_rival = False
        self.fue_magico_rival = False
        self.jugador_aturdido_este_turno = False
        self.rival_aturdido_este_turno = False

    def estado_rival(self):
        """Mismo formato de estado con el que se entreno la tabla Q (desde el punto
        de vista de 'quien ataca'): (sala=0 fijo, su_hp, hp_del_rival, su_mana, sus_pociones)."""
        return (
            0,
            bucket(self.rival.hp, self.rival.hp_max, 5),
            bucket(self.jugador.hp, self.jugador.hp_max, 5),
            bucket(self.rival.mana, self.rival.mana_max, 3),
            min(self.rival.pociones, 3),
        )

    def _tick_estados(self):
        """Aplica Sangrado/Veneno al inicio del turno. Devuelve mensajes y True si alguien murio."""
        mensajes = []
        for c in (self.jugador, self.rival):
            if c.sangrado > 0:
                d = max(1, int(c.hp_max * DANO_SANGRADO_FRAC))
                c.hp = max(0, c.hp - d)
                c.sangrado -= 1
                mensajes.append(f"{c.nombre} sangra: -{d} HP.")
            if c.veneno > 0:
                d = max(1, int(c.hp_max * DANO_VENENO_FRAC))
                c.hp = max(0, c.hp - d)
                c.veneno -= 1
                mensajes.append(f"El veneno daña a {c.nombre}: -{d} HP.")
        return mensajes, (self.jugador.hp <= 0 or self.rival.hp <= 0)

    def _resolver_accion(self, c, accion):
        """Aplica el efecto de 'accion'. Devuelve (dano_intentado, es_fisico, es_magico, mensaje)."""
        c.defendiendo = False
        if accion == ATACAR:
            dano = max(1, int(self.rng.normal(c.ataque, 1.5)))
            return dano, True, False, f"{c.nombre} ataca (fisico) por {{d}} de daño."
        if accion == DEFENDER:
            c.defendiendo = True
            return 0, False, False, f"{c.nombre} se pone en guardia."
        if accion == ESPECIAL:
            if c.mana >= 4:
                c.mana -= 4
                dano = max(2, int(self.rng.normal(c.ataque * 2.1, 2.0)))
                return dano, False, True, f"{c.nombre} lanza un golpe magico: {{d}} de daño."
            return 0, False, False, f"{c.nombre} no tiene mana para el especial."
        if accion == CURAR:
            if c.pociones > 0:
                c.pociones -= 1
                curado = int(c.hp_max * 0.4)
                antes = c.hp
                c.hp = min(c.hp_max, c.hp + curado)
                return 0, False, False, f"{c.nombre} se cura {c.hp - antes} HP."
            return 0, False, False, f"{c.nombre} no tiene pociones."
        return 0, False, False, ""

    def turno(self, accion_jugador):
        """Resuelve un turno completo: ticks de estado, aturdimiento, acciones y estados nuevos."""
        if self.terminado:
            return

        mensajes, alguien_murio = self._tick_estados()
        self.golpe_jugador = 0.0
        self.golpe_rival = 0.0
        self.fue_fisico_jugador = self.fue_magico_jugador = False
        self.fue_fisico_rival = self.fue_magico_rival = False

        if alguien_murio:
            self.log = " ".join(mensajes)
            self._revisar_fin()
            return

        # decide la accion del rival SIEMPRE con la tabla Q (aunque este aturdido, para loguearla)
        accion_rival = self.agente.decidir_accion(self.estado_rival())

        self.jugador_aturdido_este_turno = self.jugador.aturdido
        self.rival_aturdido_este_turno = self.rival.aturdido

        if self.jugador.aturdido:
            self.jugador.aturdido = False
            dano_j, mj = 0, "¡Estas aturdido y no puedes actuar!"
        else:
            dano_j, self.fue_fisico_jugador, self.fue_magico_jugador, mj = self._resolver_accion(self.jugador, accion_jugador)

        if self.rival.aturdido:
            self.rival.aturdido = False
            dano_r, mr = 0, f"{self.rival.nombre} esta aturdido y no actua."
        else:
            dano_r, self.fue_fisico_rival, self.fue_magico_rival, mr = self._resolver_accion(self.rival, accion_rival)

        # mitigacion por defensa
        if self.rival.defendiendo:
            dano_j = max(0, dano_j - self.rival.defensa * 2)
        else:
            dano_j = max(0, dano_j - self.rival.defensa)
        if self.jugador.defendiendo:
            dano_r = max(0, dano_r - self.jugador.defensa * 2)
        else:
            dano_r = max(0, dano_r - self.jugador.defensa)

        self.rival.hp = max(0, self.rival.hp - dano_j)
        self.jugador.hp = max(0, self.jugador.hp - dano_r)
        self.golpe_rival = 1.0 if dano_j > 0 else 0.0
        self.golpe_jugador = 1.0 if dano_r > 0 else 0.0

        # probabilidad de provocar estados (fisico -> sangrado, magico -> veneno/aturdido)
        if dano_j > 0 and self.fue_fisico_jugador and self.rng.random() < PROB_SANGRADO:
            self.rival.sangrado = DURACION_SANGRADO
            mensajes.append(f"¡{self.rival.nombre} queda Sangrando!")
        if dano_j > 0 and self.fue_magico_jugador:
            if self.rng.random() < PROB_VENENO:
                self.rival.veneno = DURACION_VENENO
                mensajes.append(f"¡{self.rival.nombre} queda Envenenado!")
            if self.rng.random() < PROB_ATURDIR:
                self.rival.aturdido = True
                mensajes.append(f"¡{self.rival.nombre} queda Aturdido!")
        if dano_r > 0 and self.fue_fisico_rival and self.rng.random() < PROB_SANGRADO:
            self.jugador.sangrado = DURACION_SANGRADO
            mensajes.append("¡Quedas Sangrando!")
        if dano_r > 0 and self.fue_magico_rival:
            if self.rng.random() < PROB_VENENO:
                self.jugador.veneno = DURACION_VENENO
                mensajes.append("¡Quedas Envenenado!")
            if self.rng.random() < PROB_ATURDIR:
                self.jugador.aturdido = True
                mensajes.append("¡Quedas Aturdido!")

        self.jugador.mana = min(self.jugador.mana_max, self.jugador.mana + 1)
        self.rival.mana = min(self.rival.mana_max, self.rival.mana + 1)

        mensajes.append(mj.format(d=dano_j))
        mensajes.append(mr.format(d=dano_r))
        self.log = "  ".join(mensajes)

        self._revisar_fin()
        return accion_rival

    def _revisar_fin(self):
        if self.jugador.hp <= 0 and self.rival.hp <= 0:
            self.terminado, self.ganador = True, "empate"
            self.log += "   ¡Ambos caen! Empate."
        elif self.rival.hp <= 0:
            self.terminado, self.ganador = True, "jugador"
            self.log += f"   ¡Derrotaste a {self.rival.nombre}!"
        elif self.jugador.hp <= 0:
            self.terminado, self.ganador = True, "rival"
            self.log += f"   {self.rival.nombre} te derrota."

    # ---------------- render ----------------

    def draw(self, ax, frame_t=0.0, atacando_jugador=0.0, atacando_rival=0.0,
             magia_jugador=0.0, magia_rival=0.0, golpe_jugador=0.0, golpe_rival=0.0):
        ax.clear()
        ancho, alto = 10, 10
        dibujar_fondo_mazmorra(ax, ancho, alto)

        bob_j = 0.08 * np.sin(frame_t * 2.2) + (0.05 * golpe_jugador * np.sin(frame_t * 45) if golpe_jugador > 0 else 0)
        bob_r = 0.08 * np.sin(frame_t * 2.0 + 1.0) + (0.05 * golpe_rival * np.sin(frame_t * 45) if golpe_rival > 0 else 0)

        px_j, py_j = ancho * 0.26, alto * 0.42
        px_r, py_r = ancho * 0.74, alto * 0.42

        dibujar_heroe(ax, px_j, py_j, escala=2.1, bob=bob_j, atacando=atacando_jugador, flip=False, paleta="heroe")
        dibujar_heroe(ax, px_r, py_r, escala=2.1, bob=bob_r, atacando=atacando_rival, flip=True, paleta="rival")

        if magia_jugador > 0:
            dibujar_efecto_magico(ax, px_j + 0.5, py_j + 0.15, intensidad=magia_jugador)
        if magia_rival > 0:
            dibujar_efecto_magico(ax, px_r - 0.5, py_r + 0.15, intensidad=magia_rival)

        if golpe_jugador > 0:
            dibujar_impacto(ax, px_j, alto * 0.5, intensidad=golpe_jugador, escala=1.1)
        if golpe_rival > 0:
            dibujar_impacto(ax, px_r, alto * 0.5, intensidad=golpe_rival, escala=1.1)

        if self.jugador.sangrado > 0:
            dibujar_estado_sangrado(ax, px_j - 0.15, py_j + 1.15, t=frame_t)
        if self.jugador.veneno > 0:
            dibujar_estado_veneno(ax, px_j + 0.15, py_j + 1.15, t=frame_t)
        if self.jugador.aturdido:
            dibujar_estado_aturdido(ax, px_j, py_j + 1.3, t=frame_t)
        if self.rival.sangrado > 0:
            dibujar_estado_sangrado(ax, px_r - 0.15, py_r + 1.15, t=frame_t)
        if self.rival.veneno > 0:
            dibujar_estado_veneno(ax, px_r + 0.15, py_r + 1.15, t=frame_t)
        if self.rival.aturdido:
            dibujar_estado_aturdido(ax, px_r, py_r + 1.3, t=frame_t)

        dibujar_barra_hp(ax, ancho * 0.08, alto * 0.93, ancho * 0.35, alto * 0.035,
                          self.jugador.hp / self.jugador.hp_max, color_lleno="#3ddc55")
        dibujar_barra_hp(ax, ancho * 0.57, alto * 0.93, ancho * 0.35, alto * 0.035,
                          self.rival.hp / self.rival.hp_max, color_lleno="#e74c3c")

        ax.text(ancho * 0.08, alto * 0.97,
                f"TU  HP {self.jugador.hp}/{self.jugador.hp_max}  MP {self.jugador.mana}/{self.jugador.mana_max}  "
                f"Pot {self.jugador.pociones}", color="white", fontsize=7, ha="left", va="bottom")
        ax.text(ancho * 0.92, alto * 0.97,
                f"{self.rival.nombre}  HP {self.rival.hp}/{self.rival.hp_max}  MP {self.rival.mana}/{self.rival.mana_max}  "
                f"Pot {self.rival.pociones}", color="white", fontsize=7, ha="right", va="bottom")

        ax.text(ancho * 0.5, alto * 0.05, "Duelo: Tu vs Agente-IA (Q-Learning)",
                color="#ffd27f", fontsize=9, ha="center", va="bottom", weight="bold")
        ax.text(ancho * 0.5, alto * 0.70, self.log, color="#f1f1f1", fontsize=7,
                ha="center", va="center", wrap=True,
                bbox=dict(boxstyle="round", facecolor="#120b1a", edgecolor="#5a4a73", alpha=0.85))

        ax.figure.patch.set_facecolor("#1b1424")


def _animar_turno(duelo, ax):
    """Reproduce una breve animacion (lunge fisico / orbe magico + impacto) del turno recien resuelto."""
    pasos = 12
    for sub in range(pasos):
        progreso = sub / pasos
        t = progreso * 6.0
        atacando_jugador = max(0.0, 1.0 - abs(progreso - 0.25) * 4) if duelo.fue_fisico_jugador else 0.0
        atacando_rival = max(0.0, 1.0 - abs(progreso - 0.25) * 4) if duelo.fue_fisico_rival else 0.0
        magia_jugador = max(0.0, 1.0 - abs(progreso - 0.3) * 2.5) if duelo.fue_magico_jugador else 0.0
        magia_rival = max(0.0, 1.0 - abs(progreso - 0.3) * 2.5) if duelo.fue_magico_rival else 0.0
        golpe_rival = max(0.0, 1.0 - abs(progreso - 0.42) * 6) if duelo.golpe_rival else 0.0
        golpe_jugador = max(0.0, 1.0 - abs(progreso - 0.42) * 6) if duelo.golpe_jugador else 0.0
        duelo.draw(ax, frame_t=t, atacando_jugador=atacando_jugador, atacando_rival=atacando_rival,
                   magia_jugador=magia_jugador, magia_rival=magia_rival,
                   golpe_jugador=golpe_jugador, golpe_rival=golpe_rival)
        plt.pause(0.035)
    duelo.draw(ax, frame_t=6.0)
    plt.pause(0.05)


def jugar():
    duelo = Duelo()
    plt.ion()
    fig, ax = plt.subplots(figsize=(6.5, 6.5))
    duelo.draw(ax)
    plt.pause(0.1)

    if _MUSICA_OK:
        musica.iniciar_musica_fondo()

    print("\n=== DUELO: Tu vs Agente-IA (Q-Learning) ===")
    print("1=Atacar(fisico)  2=Defender  3=Especial(magico,-4 mana)  4=Curar(pocion)  q=salir")
    print("Atacar puede provocar Sangrado. Especial puede provocar Veneno o Aturdir.\n")

    try:
        while not duelo.terminado:
            print(f"-- TU: HP {duelo.jugador.hp}/{duelo.jugador.hp_max}  Mana {duelo.jugador.mana}/{duelo.jugador.mana_max}  "
                  f"Pociones {duelo.jugador.pociones}"
                  f"{'  [SANGRANDO]' if duelo.jugador.sangrado else ''}"
                  f"{'  [ENVENENADO]' if duelo.jugador.veneno else ''}"
                  f"{'  [ATURDIDO]' if duelo.jugador.aturdido else ''}"
                  f"   ||   {duelo.rival.nombre}: HP {duelo.rival.hp}/{duelo.rival.hp_max}"
                  f"{'  [SANGRANDO]' if duelo.rival.sangrado else ''}"
                  f"{'  [ENVENENADO]' if duelo.rival.veneno else ''}"
                  f"{'  [ATURDIDO]' if duelo.rival.aturdido else ''} --")

            if duelo.jugador.aturdido:
                print("¡Estas aturdido! Pierdes este turno automaticamente.")
                accion_jugador = ATACAR  # el valor no importa, turno() lo ignora si esta aturdido
            else:
                eleccion = input("Tu accion (1-4, q para salir): ").strip().lower()
                if eleccion == "q":
                    print("Duelo abandonado.")
                    return
                mapa = {"1": ATACAR, "2": DEFENDER, "3": ESPECIAL, "4": CURAR}
                if eleccion not in mapa:
                    print("Entrada invalida, usa 1, 2, 3 o 4.")
                    continue
                accion_jugador = mapa[eleccion]

            duelo.turno(accion_jugador)
            _animar_turno(duelo, ax)
            print(duelo.log)

        if duelo.ganador == "jugador":
            print("\n¡GANASTE! Venciste al Agente-IA entrenado con Q-Learning.")
        elif duelo.ganador == "rival":
            print("\nEl Agente-IA te derroto. ¡Intenta de nuevo!")
        else:
            print("\n¡Empate!")
    finally:
        if _MUSICA_OK:
            musica.detener_musica_fondo()

    plt.ioff()
    plt.show()


if __name__ == "__main__":
    jugar()
