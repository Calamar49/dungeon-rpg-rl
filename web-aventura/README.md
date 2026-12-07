# Mazmorra Infinita (versión web)

Port a HTML/JS del modo Aventura de `dungeon-rpg-rl` (Python). Sin dependencias ni build: se despliega tal cual en Netlify (arrastrar la carpeta a Netlify Drop o conectar el repo).

Archivos: `index.html` (juego completo), `qtable_enemigo.json` (cerebro del enemigo, exportado de `q_table_enemigo.pkl`), `musica_fondo.wav`. `serve.js` solo sirve para probar en local (`node serve.js`, puerto 5193).

## Reglas
- Al pasar de piso: HP completo, +50 % de maná máx. y 1 poción por piso superado (el juego lo dice en el registro).
- Sangrado y veneno al enemigo hacen daño fijo (30 % / 35 % de tu ataque por turno).
- Ataques aturdidores: el aturdido pierde su turno y el aturdidor queda en recarga 1 turno.
- Defender según la clase: Guerrero -50 % de daño; Mago 50 % de esquivar; Pícaro 30 % de esquivar y -30 % de daño.
- Simulación de 200 partidas por clase: piso medio ≈ 6.0 / 5.2 / 5.1 (guerrero / mago / pícaro).

## El enemigo (aprendizaje por refuerzo)
El enemigo elige entre Atacar, Defenderse (recibe la mitad) y Embestir (+60 % de daño, pero recibe +25 %). Su estado es: su vida, tu vida y **tus dos últimas acciones**, así que aprende a contrarrestar patrones (p. ej. embestir cuando sueles curarte). La tabla Q se entrenó con `train_enemigo.py` contra jugadores simulados de 6 estilos distintos, y además **sigue aprendiendo durante tu partida** (tasa 0.10, 5 % de exploración).
