# Mazmorra RPG por turnos con Aprendizaje por Refuerzo (Q-Learning)

Juego de rol por turnos construido en Python (Matplotlib + NumPy) donde un
agente de **Aprendizaje por Refuerzo (Q-Learning tabular)** aprende, por
ensayo y error durante miles de combates simulados, qué acción conviene
tomar en cada situación de una mazmorra. Todo el arte (personajes, efectos,
mazmorra) está dibujado de forma procedural con Matplotlib — no usa
imágenes ni assets descargados de internet.

## Qué incluye

- `environment.py` — el entorno de la mazmorra original (6 salas fijas:
  Slime → Goblin → Esqueleto → Orco → Wraith → Dragón), con sistema de
  estados (Sangrado, Veneno, Aturdido), niveles y maná.
- `agent.py` — el agente de Q-Learning (tabla Q, política epsilon-greedy,
  actualización por ecuación de Bellman).
- `ENTRENAMIENTO_RL.md` — explicación del entrenamiento por refuerzo (estados, recompensas, Bellman).
- `train_enemigo.py` — entrena al ENEMIGO del modo Aventura (Q-Learning, ver `ENTRENAMIENTO_RL.md`).
- `train.py` — entrena al héroe (40 000 episodios) y genera
  `entrenamiento.png` con las curvas de progreso y `q_table.pkl` con la
  tabla aprendida.
- `sprites.py` — todo el arte de los personajes y efectos, dibujado con
  figuras de Matplotlib (sin imágenes externas).
- `musica.py` — música de fondo de 8 bits generada por código (ondas
  cuadradas), sin archivos de audio descargados.
- `demo.py` — muestra al agente ya entrenado recorriendo la mazmorra solo
  (modo espectador). Con `--gif` genera `demo.gif`.
- `duelo.py` — modo de duelo por consola: el jugador contra el agente
  entrenado, 1 vs 1.
- `ataques.py` — catálogo de ataques físicos/mágicos específicos y las
  clases de personaje (Guerrero, Mago, Pícaro) con sus potenciadores.
- **`aventura.py`** — el modo principal: interfaz gráfica con menús de
  botones, selección de clase antes de empezar, HUD completo, submenús de
  ataques por tipo, mazmorra **infinita** (los pisos nunca se acaban y
  escalan en dificultad) y animaciones simultáneas del turno del jugador y
  del enemigo (decidido por la tabla Q entrenada).

## Cómo se usó el Aprendizaje por Refuerzo

El agente no "sabe jugar" de fábrica: se entrena offline, en miles de
combates simulados contra la mazmorra (`train.py`), probando acciones al
azar al principio (exploración) y favoreciendo cada vez más las acciones
que le dieron buena recompensa en el pasado (explotación), hasta converger
en una política casi óptima. Esa política aprendida queda guardada en
`q_table.pkl` y es la que usan `demo.py`, `duelo.py` y `aventura.py` para
decidir qué hace el enemigo en cada turno — ya no se entrena en vivo, solo
consulta lo aprendido.

## Requisitos

- Python 3.10+ (probado con `py -3.10` en Windows)
- Paquetes: `numpy`, `matplotlib`, `pillow`

```bash
pip install -r requirements.txt
```

## Cómo jugar

```bash
python aventura.py      # modo principal: menus, clases, mazmorra infinita
python duelo.py         # duelo 1 vs 1 por consola contra el agente
python demo.py          # ver al agente jugar solo
python train.py         # volver a entrenar al agente desde cero
```

En `aventura.py`:

1. Elige tu clase (Guerrero, Mago o Pícaro) — cada una se especializa en un
   tipo de ataque y tiene bonos pasivos distintos.
2. En combate usa los botones: **Atacar** / **Defender** / **Especial** /
   **Curar**. Atacar y Especial abren un submenú con los ataques concretos
   disponibles para tu clase.
3. Cada ataque tiene su propia animación y puede provocar Sangrado, Veneno
   o Aturdimiento con cierta probabilidad.
4. Al derrotar un enemigo avanzas de piso; la mazmorra no tiene fin — el
   marcador es "hasta qué piso llegaste".
5. Al pasar de piso descansas (HP completo, +50 % maná) y por cada piso superado ganas
   una poción; el juego lo muestra en el registro.
6. Sangrado y veneno al enemigo hacen daño fijo (30 % / 35 % de tu ataque
   por turno). Los ataques aturdidores hacen perder el turno al rival y
   quedan en recarga 1 turno.
7. Clases y monstruos reequilibrados (simulación: piso medio ≈ 6.2 guerrero,
   5.2 mago, 5.3 pícaro).

## Versión web (jugable en el navegador)

La carpeta `web/` es una traducción completa a HTML + JavaScript puro de
los dos modos jugables (**Aventura** y **Duelo**, con selector al entrar),
pensada para publicarse en Netlify sin ningún servidor:

- `web/motor.js` — el agente (tabla Q + política greedy) y las reglas de
  combate de `aventura.py`/`duelo.py`, traducidas línea por línea.
- `web/sprites.js` — el mismo arte de `sprites.py`, redibujado con
  `<canvas>` (mismas paletas, mismas formas, mismas animaciones).
- `web/musica.js` — la misma melodía 8-bit de `musica.py`, sintetizada en
  vivo con la Web Audio API (en vez de generar un .wav con winsound).
- `web/modelo/` — `q_table.pkl`, el catálogo de ataques/clases y los
  enemigos, exportados a JSON **directamente desde el Python real** con
  `exportar_web.py` (no transcritos a mano).
- Un tercer modo, **"📊 Tabla Q"**, muestra la tabla aprendida: eliges sala,
  maná y pociones y ves una cuadrícula (tu HP × HP del enemigo) coloreada
  según la acción que el agente prefiere en cada estado, con los 4 valores Q
  al pasar el mouse. Las celdas grises son estados nunca visitados en el
  entrenamiento (por eso el enemigo en combate, que siempre consulta un
  estado con maná 0, casi nunca encuentra datos y termina atacando).

**Cómo regenerar los datos** si reentrenas (`python train.py`) o cambias
algo en `ataques.py`/`environment.py`:

```bash
python exportar_web.py   # vuelve a escribir web/modelo/*.json
```

**Verificación de paridad:** `exportar_web.py` también genera
`web/modelo/paridad.json` con 400+ pares (estado → acción) consultados a
la tabla Q real en Python. Abrir la página con `?prueba=1`
(`index.html?prueba=1`) hace que el JavaScript resuelva esos mismos
estados y compare el resultado — debe decir "402/402 casos idénticos".

**Cómo probarlo en local:**

```bash
cd web
python -m http.server 8000   # y abrir http://localhost:8000
```

**Cómo publicarlo:** arrastrar la carpeta `web/` completa a
[netlify.com](https://netlify.com) (ya incluye `netlify.toml` y
`_headers`); no hace falta ningún servidor ni túnel, queda como sitio
estático con un enlace público fijo.

## Créditos

Proyecto académico de Aprendizaje por Refuerzo. Todo el arte, sonido y
contenido es generado por código propio (sin descargas de terceros).

## Defender (según la clase)
- Guerrero: recibe 50 % menos de daño.
- Mago: 50 % de probabilidad de esquivar el siguiente golpe.
- Pícaro: ambos, más suaves (30 % de esquivar y 30 % menos de daño).

## Enemigo con aprendizaje por refuerzo propio (modo Aventura)
`train_enemigo.py` entrena un agente que juega **como el enemigo** (Atacar / Defenderse / Embestir) con las reglas reales del Aventura, contra jugadores simulados de 6 estilos. Su estado incluye tus dos últimas acciones, y en la partida sigue aprendiendo de ti. `aventura.py` carga `q_table_enemigo.pkl`. Detalles y resultados en `ENTRENAMIENTO_RL.md`.

`web-aventura/` es la versión de un solo archivo del modo Aventura con este enemigo (la que está desplegada en Netlify de Brayan). La carpeta `web/` es la versión de Calamar49 y todavía usa el enemigo anterior.
