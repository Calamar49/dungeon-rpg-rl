"""
Dibuja los "modelos de personajes" del RPG usando unicamente figuras de
Matplotlib (sin descargar ningun asset externo). Cada funcion devuelve la
lista de patches que agrega al Axes, para poder borrarlos/animarlos despues.

Personajes: heroe, slime, goblin, esqueleto, orco, wraith (fantasma), dragon (jefe final).
"""
import numpy as np
import matplotlib.patches as mpatches

PALETAS = {
    "heroe":    {"piel": "#f0c9a0", "ropa": "#2b5fa5", "ropa2": "#1d3f73", "metal": "#c7cdd4", "detalle": "#d4af37"},
    "rival":    {"piel": "#e8b48a", "ropa": "#8a1f2b", "ropa2": "#5c1319", "metal": "#d8c0a0", "detalle": "#dedede"},
    "slime":    {"cuerpo": "#4fd67a", "cuerpo2": "#2fa858", "ojo": "#143d1f"},
    "goblin":   {"piel": "#7fae4e", "ropa": "#6b4423", "ropa2": "#4a2e17", "detalle": "#c0392b"},
    "esqueleto":{"hueso": "#eef0e6", "hueso2": "#cfd2c2", "detalle": "#5a5a5a"},
    "orco":     {"piel": "#5c7a4a", "ropa": "#5a3a22", "ropa2": "#3d2715", "detalle": "#8b0000"},
    "wraith":   {"cuerpo": "#8a7ab5", "cuerpo2": "#4e3f72", "ojo": "#e0e0ff"},
    "dragon":   {"piel": "#8b1e1e", "piel2": "#5e1212", "ala": "#3a0d0d", "detalle": "#ffcf40"},
}


def _circ(cx, cy, r, color, z=2):
    return mpatches.Circle((cx, cy), r, facecolor=color, edgecolor="black", linewidth=1.2, zorder=z)


def _rect(x, y, w, h, color, z=2, angle=0):
    # Rectangle simple (mucho mas rapido de renderizar que FancyBboxPatch en animaciones)
    return mpatches.Rectangle((x, y), w, h, facecolor=color, edgecolor="black", linewidth=1.1, zorder=z)


def _poly(puntos, color, z=2):
    return mpatches.Polygon(puntos, closed=True, facecolor=color, edgecolor="black", linewidth=1.1, zorder=z)


def dibujar_heroe(ax, x, y, escala=1.0, bob=0.0, atacando=0.0, flip=False, paleta="heroe"):
    """Dibuja al heroe (espadachin). bob = desplazamiento vertical de 'idle'.
    atacando en [0,1] desplaza al heroe hacia adelante (lunge) con la espada.
    paleta permite reusar el mismo dibujo con otros colores (p.ej. el rival del duelo)."""
    s = escala
    dx = 0.35 * atacando * (-1 if flip else 1)
    px = x + dx
    py = y + bob
    pal = PALETAS[paleta]
    patches = []
    # piernas
    patches.append(_rect(px - 0.18 * s, py - 0.55 * s, 0.14 * s, 0.35 * s, pal["ropa2"]))
    patches.append(_rect(px + 0.04 * s, py - 0.55 * s, 0.14 * s, 0.35 * s, pal["ropa2"]))
    # torso (armadura)
    patches.append(_rect(px - 0.22 * s, py - 0.25 * s, 0.44 * s, 0.4 * s, pal["ropa"]))
    patches.append(_rect(px - 0.22 * s, py - 0.25 * s, 0.44 * s, 0.1 * s, pal["detalle"]))
    # cabeza
    patches.append(_circ(px, py + 0.28 * s, 0.17 * s, pal["piel"], z=3))
    # casco
    patches.append(mpatches.Wedge((px, py + 0.28 * s), 0.19 * s, 20, 160,
                                   facecolor=pal["metal"], edgecolor="black", linewidth=1, zorder=4))
    # escudo
    lado = -1 if flip else 1
    patches.append(_rect(px - lado * 0.33 * s, py - 0.1 * s, 0.1 * s, 0.28 * s, pal["metal"], z=1))
    # espada (se extiende al atacar)
    largo = 0.3 * s + 0.25 * s * atacando
    ex = px + lado * (0.3 * s)
    patches.append(mpatches.Rectangle((ex, py), largo * lado, 0.055 * s,
                                       facecolor=pal["metal"], edgecolor="black", linewidth=1, zorder=5))
    for p in patches:
        ax.add_patch(p)
    return patches


def _monstruo_humanoide(ax, x, y, escala, bob, atacando, flip, pal, piel_k="piel", ropa_k="ropa", cabeza_extra=None):
    s = escala
    dx = 0.3 * atacando * (1 if flip else -1)
    px = x + dx
    py = y + bob
    patches = []
    patches.append(_rect(px - 0.16 * s, py - 0.5 * s, 0.13 * s, 0.3 * s, pal.get(ropa_k, pal.get("ropa2", "#333"))))
    patches.append(_rect(px + 0.03 * s, py - 0.5 * s, 0.13 * s, 0.3 * s, pal.get(ropa_k, pal.get("ropa2", "#333"))))
    patches.append(_rect(px - 0.2 * s, py - 0.22 * s, 0.4 * s, 0.34 * s, pal.get(ropa_k, "#555")))
    patches.append(_circ(px, py + 0.25 * s, 0.18 * s, pal.get(piel_k, pal.get("cuerpo", "#8a8")), z=3))
    # ojos
    lado = -1 if flip else 1
    patches.append(_circ(px + lado * 0.07 * s, py + 0.27 * s, 0.035 * s, pal.get("detalle", pal.get("ojo", "red")), z=4))
    patches.append(_circ(px - lado * 0.07 * s, py + 0.27 * s, 0.035 * s, pal.get("detalle", pal.get("ojo", "red")), z=4))
    if cabeza_extra:
        patches.extend(cabeza_extra(px, py, s, lado))
    for p in patches:
        ax.add_patch(p)
    return patches


def dibujar_goblin(ax, x, y, escala=0.85, bob=0.0, atacando=0.0, flip=True):
    pal = PALETAS["goblin"]

    def orejas(px, py, s, lado):
        return [_poly([(px - 0.2 * s, py + 0.3 * s), (px - 0.33 * s, py + 0.42 * s), (px - 0.16 * s, py + 0.35 * s)], pal["piel"]),
                _poly([(px + 0.2 * s, py + 0.3 * s), (px + 0.33 * s, py + 0.42 * s), (px + 0.16 * s, py + 0.35 * s)], pal["piel"])]

    return _monstruo_humanoide(ax, x, y, escala, bob, atacando, flip, pal, cabeza_extra=orejas)


def dibujar_esqueleto(ax, x, y, escala=0.9, bob=0.0, atacando=0.0, flip=True):
    pal = PALETAS["esqueleto"]
    s = escala
    dx = 0.3 * atacando * (1 if flip else -1)
    px, py = x + dx, y + bob
    patches = []
    patches.append(_rect(px - 0.15 * s, py - 0.5 * s, 0.1 * s, 0.3 * s, pal["hueso"]))
    patches.append(_rect(px + 0.05 * s, py - 0.5 * s, 0.1 * s, 0.3 * s, pal["hueso"]))
    patches.append(_rect(px - 0.18 * s, py - 0.22 * s, 0.36 * s, 0.32 * s, pal["hueso2"]))
    for i in range(3):
        patches.append(_rect(px - 0.14 * s, py - 0.18 * s + i * 0.09 * s, 0.28 * s, 0.03 * s, pal["detalle"], z=3))
    patches.append(_circ(px, py + 0.25 * s, 0.17 * s, pal["hueso"], z=4))
    lado = -1 if flip else 1
    patches.append(_circ(px + lado * 0.06 * s, py + 0.26 * s, 0.03 * s, "black", z=5))
    patches.append(_circ(px - lado * 0.06 * s, py + 0.26 * s, 0.03 * s, "black", z=5))
    for p in patches:
        ax.add_patch(p)
    return patches


def dibujar_orco(ax, x, y, escala=1.1, bob=0.0, atacando=0.0, flip=True):
    pal = PALETAS["orco"]

    def colmillos(px, py, s, lado):
        return [_poly([(px - 0.05 * s, py + 0.14 * s), (px - 0.08 * s, py + 0.06 * s), (px - 0.02 * s, py + 0.12 * s)], "white"),
                _poly([(px + 0.05 * s, py + 0.14 * s), (px + 0.08 * s, py + 0.06 * s), (px + 0.02 * s, py + 0.12 * s)], "white")]

    return _monstruo_humanoide(ax, x, y, escala, bob, atacando, flip, pal, cabeza_extra=colmillos)


def dibujar_wraith(ax, x, y, escala=0.95, bob=0.0, atacando=0.0, flip=True):
    pal = PALETAS["wraith"]
    s = escala
    dx = 0.3 * atacando * (1 if flip else -1)
    px, py = x + dx, y + bob
    patches = []
    cuerpo = _poly([
        (px - 0.22 * s, py - 0.1 * s), (px - 0.24 * s, py - 0.45 * s), (px - 0.1 * s, py - 0.35 * s),
        (px, py - 0.5 * s), (px + 0.1 * s, py - 0.35 * s), (px + 0.24 * s, py - 0.45 * s),
        (px + 0.22 * s, py - 0.1 * s), (px, py + 0.1 * s)
    ], pal["cuerpo"])
    patches.append(cuerpo)
    patches.append(_circ(px, py + 0.22 * s, 0.17 * s, pal["cuerpo2"], z=3))
    lado = -1 if flip else 1
    patches.append(_circ(px + lado * 0.06 * s, py + 0.23 * s, 0.035 * s, pal["ojo"], z=4))
    patches.append(_circ(px - lado * 0.06 * s, py + 0.23 * s, 0.035 * s, pal["ojo"], z=4))
    for p in patches:
        ax.add_patch(p)
    return patches


def dibujar_dragon(ax, x, y, escala=1.6, bob=0.0, atacando=0.0, flip=True):
    pal = PALETAS["dragon"]
    s = escala
    dx = 0.3 * atacando * (1 if flip else -1)
    px, py = x + dx, y + bob
    lado = -1 if flip else 1
    patches = []
    # alas
    patches.append(_poly([(px - lado * 0.1 * s, py + 0.1 * s), (px - lado * 0.55 * s, py + 0.45 * s),
                           (px - lado * 0.35 * s, py + 0.0 * s), (px - lado * 0.5 * s, py - 0.2 * s)], pal["ala"], z=1))
    patches.append(_poly([(px + lado * 0.1 * s, py + 0.1 * s), (px + lado * 0.55 * s, py + 0.45 * s),
                           (px + lado * 0.35 * s, py + 0.0 * s), (px + lado * 0.5 * s, py - 0.2 * s)], pal["ala"], z=1))
    # cola
    patches.append(_poly([(px, py - 0.3 * s), (px + lado * 0.5 * s, py - 0.55 * s), (px + lado * 0.1 * s, py - 0.25 * s)], pal["piel2"], z=1))
    # cuerpo
    patches.append(_circ(px, py - 0.05 * s, 0.32 * s, pal["piel"], z=2))
    # cabeza (hocico)
    patches.append(_circ(px + lado * 0.3 * s, py + 0.15 * s, 0.2 * s, pal["piel"], z=3))
    patches.append(_poly([(px + lado * 0.45 * s, py + 0.1 * s), (px + lado * 0.68 * s, py + 0.08 * s), (px + lado * 0.45 * s, py + 0.0 * s)], pal["piel2"], z=3))
    # cuernos
    patches.append(_poly([(px + lado * 0.18 * s, py + 0.32 * s), (px + lado * 0.25 * s, py + 0.5 * s), (px + lado * 0.3 * s, py + 0.3 * s)], pal["detalle"], z=4))
    # ojo
    patches.append(_circ(px + lado * 0.35 * s, py + 0.17 * s, 0.035 * s, pal["detalle"], z=5))
    for p in patches:
        ax.add_patch(p)
    return patches


DIBUJANTES = {
    "slime": None,  # definido abajo (forma distinta, no humanoide)
    "goblin": dibujar_goblin,
    "esqueleto": dibujar_esqueleto,
    "orco": dibujar_orco,
    "wraith": dibujar_wraith,
    "dragon": dibujar_dragon,
}


def dibujar_slime(ax, x, y, escala=0.75, bob=0.0, atacando=0.0, flip=True):
    pal = PALETAS["slime"]
    s = escala
    dx = 0.25 * atacando * (1 if flip else -1)
    px, py = x + dx, y + bob
    patches = []
    patches.append(mpatches.Ellipse((px, py - 0.15 * s), 0.6 * s, 0.4 * s, facecolor=pal["cuerpo"],
                                     edgecolor="black", linewidth=1.2, zorder=2))
    patches.append(mpatches.Ellipse((px, py + 0.02 * s), 0.46 * s, 0.4 * s, facecolor=pal["cuerpo2"],
                                     edgecolor="black", linewidth=1.2, zorder=3))
    lado = -1 if flip else 1
    patches.append(_circ(px + lado * 0.08 * s, py + 0.05 * s, 0.04 * s, pal["ojo"], z=4))
    patches.append(_circ(px - lado * 0.08 * s, py + 0.05 * s, 0.04 * s, pal["ojo"], z=4))
    for p in patches:
        ax.add_patch(p)
    return patches


DIBUJANTES["slime"] = dibujar_slime


def dibujar_monstruo(ax, tipo, x, y, escala=1.0, bob=0.0, atacando=0.0, flip=True):
    return DIBUJANTES[tipo](ax, x, y, escala=escala, bob=bob, atacando=atacando, flip=flip)


def dibujar_impacto(ax, x, y, intensidad=1.0, escala=1.0, color="#fff066"):
    """Dibuja un destello de impacto (estrella radiante) cuando un golpe conecta.
    intensidad en [0,1]: 0 = invisible, 1 = maximo tamaño/opacidad. Se usa un solo
    frame (o un par) justo cuando el daño se aplica, para que se sienta el golpe."""
    if intensidad <= 0:
        return []
    s = escala * (0.55 + 0.25 * intensidad)
    puntas = 8
    puntos = []
    for i in range(puntas * 2):
        ang = np.pi * i / puntas
        r = s if i % 2 == 0 else s * 0.4
        puntos.append((x + r * np.cos(ang), y + r * np.sin(ang)))
    patch = mpatches.Polygon(puntos, closed=True, facecolor=color, edgecolor="#ff8c00",
                              linewidth=1.2, alpha=min(1.0, 0.5 + 0.5 * intensidad), zorder=20)
    ax.add_patch(patch)
    return [patch]


def dibujar_efecto_magico(ax, x, y, intensidad=1.0, color="#7fd8ff"):
    """Aura/orbe magico: lo usan los ataques tipo 'Especial' (magicos) en vez del
    lunge con espada, para distinguir visualmente ataque fisico vs magico."""
    if intensidad <= 0:
        return []
    patches = []
    r = 0.35 + 0.15 * intensidad
    patches.append(mpatches.Circle((x, y), r, facecolor=color, edgecolor="#e8fbff",
                                    alpha=0.35 * intensidad, linewidth=1.0, zorder=15))
    for i in range(5):
        ang = i * (2 * np.pi / 5) + intensidad * 2.0
        rr = r * 1.6
        patches.append(mpatches.Circle((x + rr * np.cos(ang), y + rr * np.sin(ang)), 0.05,
                                        facecolor="#ffffff", alpha=0.8 * intensidad, zorder=16))
    for p in patches:
        ax.add_patch(p)
    return patches


def dibujar_estado_sangrado(ax, x, y, t=0.0):
    """Gotas de sangre cayendo: indica que el personaje tiene Sangrado activo."""
    patches = []
    for i in range(2):
        fase = (t * 1.3 + i * 0.6) % 1.0
        gy = y - fase * 0.5
        alpha = max(0.0, 1.0 - fase)
        patches.append(mpatches.Circle((x - 0.1 + i * 0.2, gy), 0.045, facecolor="#c0392b",
                                        alpha=alpha, edgecolor="none", zorder=18))
    for p in patches:
        ax.add_patch(p)
    return patches


def dibujar_estado_veneno(ax, x, y, t=0.0):
    """Burbujas moradas ascendentes: indica Veneno activo."""
    patches = []
    for i in range(2):
        fase = (t * 0.9 + i * 0.5) % 1.0
        gy = y + fase * 0.45
        alpha = max(0.0, 1.0 - fase) * 0.85
        patches.append(mpatches.Circle((x + 0.12 - i * 0.24, gy), 0.04 + 0.02 * fase,
                                        facecolor="#8e44ad", alpha=alpha, edgecolor="none", zorder=18))
    for p in patches:
        ax.add_patch(p)
    return patches


def dibujar_estado_aturdido(ax, x, y, t=0.0):
    """Estrellitas girando arriba de la cabeza: indica Aturdido (pierde el turno)."""
    patches = []
    for i in range(3):
        ang = t * 4.0 + i * (2 * np.pi / 3)
        ex = x + 0.22 * np.cos(ang)
        ey = y + 0.08 * np.sin(ang)
        patches.append(mpatches.RegularPolygon((ex, ey), numVertices=5, radius=0.045,
                                                 facecolor="#ffe066", edgecolor="#b8860b",
                                                 linewidth=0.6, zorder=19))
    for p in patches:
        ax.add_patch(p)
    return patches


def dibujar_barra_hp(ax, x, y, w, h, frac, color_lleno="#3ddc55", color_vacio="#4a1515", z=10):
    frac = max(0.0, min(1.0, frac))
    ax.add_patch(mpatches.Rectangle((x, y), w, h, facecolor=color_vacio, edgecolor="black", linewidth=1, zorder=z))
    if frac > 0:
        ax.add_patch(mpatches.Rectangle((x, y), w * frac, h, facecolor=color_lleno, edgecolor="none", zorder=z + 1))


def dibujar_fondo_mazmorra(ax, ancho, alto, sala_idx=0):
    ax.set_xlim(0, ancho)
    ax.set_ylim(0, alto)
    ax.set_facecolor("#1b1424")
    ax.set_xticks([])
    ax.set_yticks([])
    # piso
    ax.add_patch(mpatches.Rectangle((0, 0), ancho, alto * 0.42, facecolor="#2e2338", zorder=0))
    for gx in np.arange(0, ancho, ancho / 10):
        ax.plot([gx, gx], [0, alto * 0.42], color="#241a30", linewidth=1, zorder=0)
    # antorchas
    for tx in (ancho * 0.08, ancho * 0.92):
        ax.add_patch(mpatches.Rectangle((tx - 0.03 * ancho, alto * 0.55), 0.06 * ancho, 0.3 * alto,
                                         facecolor="#3a2a1a", zorder=0))
        ax.add_patch(mpatches.Circle((tx, alto * 0.86), 0.035 * ancho, facecolor="#ffb347", zorder=0))
        ax.add_patch(mpatches.Circle((tx, alto * 0.86), 0.02 * ancho, facecolor="#ff6a00", zorder=0))
