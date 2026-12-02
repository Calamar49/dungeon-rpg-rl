"""
Genera una pista de musica de fondo estilo "8-bit" puramente por codigo
(onda cuadrada sintetizada con numpy, sin descargar ningun archivo de audio),
la guarda como WAV y la reproduce en loop durante el duelo usando winsound
(incluido en Python en Windows, no requiere instalar nada).
"""
import os
import struct
import wave

import numpy as np

RUTA_WAV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "musica_fondo.wav")
SAMPLE_RATE = 22050

# melodia en semitonos relativos a A3 (220 Hz), estilo arpegio de mazmorra (La menor)
NOTAS = [0, 3, 7, 12, 7, 3, 0, -5, 0, 3, 7, 10, 7, 3, 0, -5]
DUR_NOTA = 0.18  # segundos por nota


def _onda_cuadrada(freq, duracion, volumen=0.22):
    n = int(SAMPLE_RATE * duracion)
    t = np.arange(n) / SAMPLE_RATE
    onda = np.sign(np.sin(2 * np.pi * freq * t))
    # envolvente simple (ataque/decaimiento) para evitar "clicks"
    env = np.ones(n)
    ataque = max(1, int(n * 0.08))
    caida = max(1, int(n * 0.25))
    env[:ataque] = np.linspace(0, 1, ataque)
    env[-caida:] *= np.linspace(1, 0, caida)
    return onda * env * volumen


def generar_musica_fondo(ruta=RUTA_WAV, repeticiones=4):
    """Genera (si no existe) un WAV con un loop 8-bit sencillo y lo guarda en disco."""
    if os.path.exists(ruta):
        return ruta
    bloque = []
    for semitono in NOTAS:
        freq = 220.0 * (2 ** (semitono / 12))
        bloque.append(_onda_cuadrada(freq, DUR_NOTA))
        # un "bajo" una octava abajo sonando junto, para que no se sienta tan vacio
    melodia = np.concatenate(bloque)
    bajo_freqs = [110.0, 110.0, 164.81, 164.81] * (len(NOTAS) // 4)
    bajo = np.concatenate([_onda_cuadrada(f, DUR_NOTA * 4, volumen=0.12) for f in bajo_freqs[:len(NOTAS) // 4]])
    bajo = np.tile(bajo, 1)[:len(melodia)]
    if len(bajo) < len(melodia):
        bajo = np.pad(bajo, (0, len(melodia) - len(bajo)))

    pista = melodia + bajo
    pista_completa = np.tile(pista, repeticiones)
    pista_completa = np.clip(pista_completa, -1.0, 1.0)
    muestras = (pista_completa * 32767).astype(np.int16)

    with wave.open(ruta, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(muestras.tobytes())
    return ruta


def iniciar_musica_fondo():
    """Genera (si hace falta) y reproduce la musica de fondo en loop, sin bloquear el programa."""
    try:
        import winsound
        ruta = generar_musica_fondo()
        winsound.PlaySound(ruta, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP)
    except Exception as e:
        print(f"(No se pudo reproducir musica de fondo: {e})")


def detener_musica_fondo():
    try:
        import winsound
        winsound.PlaySound(None, winsound.SND_PURGE)
    except Exception:
        pass


if __name__ == "__main__":
    ruta = generar_musica_fondo()
    print("Musica generada en:", ruta)
