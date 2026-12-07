# Mazmorra Infinita (versión web)

Port a HTML/JS del modo Aventura de `dungeon-rpg-rl` (Python). Sin dependencias ni build: se despliega tal cual en Netlify (arrastrar la carpeta a Netlify Drop o conectar el repo).

Archivos: `index.html` (juego completo), `qtable.json` (tabla Q exportada de `q_table.pkl`), `musica_fondo.wav`. `serve.js` solo sirve para probar en local (`node serve.js`, puerto 5193).

## Reglas respecto a la versión original
- Al pasar de piso: HP completo (100 %) y +50 % de maná máx., y 1 poción por cada piso superado (el juego lo dice en el registro).
- Sangrado y veneno al enemigo hacen daño fijo (30 % / 35 % de tu ataque por turno), ya no un % de su vida.
- Ataques aturdidores (Golpe Aturdidor, Onda Aturdidora): el aturdido pierde su turno y el aturdidor queda en recarga 1 turno.
- Mago, Pícaro y monstruos reequilibrados; simulación de 300 partidas por clase: piso medio 6.2 / 5.2 / 5.3 (guerrero / mago / pícaro).

## Nota sobre el aprendizaje por refuerzo
El enemigo consulta la tabla Q con el estado espejo `(0, hp_enemigo, hp_jugador, 0, 0)`. Ese estado no existe en la tabla entrenada (sala 0 solo aparece con maná 2), así que en la práctica siempre cae al valor por defecto y ataca. Es igual que en la versión Python; para que el enemigo use de verdad la política aprendida habría que reentrenar con ese estado.

## Defender (según la clase)
- Guerrero: recibe 50 % menos de daño.
- Mago: 50 % de probabilidad de esquivar el golpe.
- Pícaro: ambos, más suaves (30 % de esquivar y 30 % menos de daño).
