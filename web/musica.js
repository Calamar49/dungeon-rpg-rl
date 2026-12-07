/* Musica de fondo de 8 bits, traduccion de musica.py: en vez de sintetizar un WAV en disco con
 * numpy y reproducirlo con winsound (solo Windows), aqui se programan osciladores de onda cuadrada
 * en vivo con la Web Audio API — misma melodia, mismas notas, mismo "envelope" de ataque/caida. */
"use strict";

class MusicaFondo {
  constructor() {
    this.NOTAS = [0, 3, 7, 12, 7, 3, 0, -5, 0, 3, 7, 10, 7, 3, 0, -5];   // semitonos relativos a A3 (220 Hz)
    this.BAJO = [110.0, 110.0, 164.81, 164.81];                          // una octava abajo, 1 nota cada 4 de la melodia
    this.DUR = 0.18;                                                     // segundos por nota (= DUR_NOTA en musica.py)
    this.ctx = null; this.timer = null; this.indice = 0; this.proximoTiempo = 0;
  }
  _tono(freq, inicio, duracion, volumen) {
    const ctx = this.ctx, osc = ctx.createOscillator(), gain = ctx.createGain();
    osc.type = "square"; osc.frequency.setValueAtTime(freq, inicio);
    const ataque = duracion * 0.08, caida = duracion * 0.25, fin = inicio + duracion;
    gain.gain.setValueAtTime(0, inicio);
    gain.gain.linearRampToValueAtTime(volumen, inicio + ataque);
    gain.gain.setValueAtTime(volumen, Math.max(inicio + ataque, fin - caida));
    gain.gain.linearRampToValueAtTime(0, fin);
    osc.connect(gain); gain.connect(ctx.destination);
    osc.start(inicio); osc.stop(fin + 0.02);
  }
  _programarNota(i, tiempo) {
    const semitono = this.NOTAS[i % this.NOTAS.length], freq = 220 * Math.pow(2, semitono / 12);
    this._tono(freq, tiempo, this.DUR, 0.17);
    if (i % 4 === 0) this._tono(this.BAJO[Math.floor(i / 4) % this.BAJO.length], tiempo, this.DUR * 4, 0.09);
  }
  iniciar() {
    if (this.ctx) return;                       // ya sonando
    try {
      this.ctx = new (window.AudioContext || window.webkitAudioContext)();
      this.indice = 0; this.proximoTiempo = this.ctx.currentTime + 0.05;
      this.timer = setInterval(() => {
        while (this.proximoTiempo < this.ctx.currentTime + 0.3) {       // agenda con un poco de anticipacion
          this._programarNota(this.indice, this.proximoTiempo);
          this.proximoTiempo += this.DUR; this.indice++;
        }
      }, 60);
    } catch (e) { console.warn("No se pudo iniciar la musica de fondo:", e); }
  }
  detener() {
    if (this.timer) clearInterval(this.timer);
    this.timer = null;
    if (this.ctx) { const c = this.ctx; this.ctx = null; c.close().catch(() => {}); }
  }
}
