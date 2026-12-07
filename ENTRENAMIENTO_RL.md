# Entrenamiento por refuerzo (Q-Learning)

Es la parte central del proyecto. Archivos: `environment.py` (el mundo y las recompensas), `agent.py` (el agente y la ecuación de Bellman) y `train.py` (el bucle de entrenamiento). Resultado: `q_table.pkl` y `entrenamiento.png`.

## Cómo aprende
1. **Entorno** (`Environment`): un héroe recorre 6 salas con enemigos cada vez más fuertes. En cada turno elige una acción: Atacar, Defender, Especial o Curar.
2. **Estado** `(sala, HP héroe, HP enemigo, maná, pociones)`, con HP y maná agrupados en casillas (5, 5 y 3). La tabla Q tiene una fila de 4 valores por estado visto (560 en el entrenamiento).
3. **Recompensa**: positiva por hacer daño y ganar, negativa por recibir daño y morir (la lista completa está en el docstring de `Environment.step`).
4. **Actualización** (ecuación de Bellman), en `Agente.actualizar`:

   `Q(s,a) ← Q(s,a) + α · [ r + γ · max Q(s',a') − Q(s,a) ]`

5. **Exploración** (`epsilon-greedy`): empieza con ε = 1 (todo al azar) y decae ×0.9992 por episodio hasta 0.05.

## Hiperparámetros
| Parámetro | Valor | Significado |
|---|---|---|
| α (aprendizaje) | 0.15 | cuánto corrige cada experiencia |
| γ (descuento) | 0.95 | cuánto importa el futuro |
| ε inicial / mínimo / decaimiento | 1.0 / 0.05 / 0.9992 | exploración |
| Episodios | 40 000 | corridas de mazmorra |

## Cómo reproducirlo
```
pip install -r requirements.txt
python train.py        # entrena, guarda q_table.pkl y entrenamiento.png
python demo.py         # ver al agente jugar con lo aprendido
python aventura.py     # modo Aventura jugable (ver el enemigo más abajo)
```

## Entrenamiento del ENEMIGO del modo Aventura (`train_enemigo.py`)
`train.py` entrena al **héroe** en un entorno aparte; esa tabla (`q_table.pkl`) no se usa en el modo Aventura. Para que el enemigo del Aventura aprenda de verdad hay un segundo entrenamiento:
- **Agente:** el enemigo. Acciones: Atacar, Defenderse (recibe la mitad del daño) y Embestir (+60 % de daño, pero recibe +25 %).
- **Estado:** vida del enemigo, vida del jugador y las **dos últimas acciones del jugador** (así puede aprender patrones: "después de curarse suele atacar").
- **Recompensa:** +0.15 por daño al jugador, -0.10 por daño recibido, +8 si gana y -8 si pierde.
- **Entorno:** las reglas reales de `aventura.py`, contra jugadores simulados de 6 estilos (agresivo, defensivo, curandero, cíclico, "fuerte" y aleatorio) con las 3 clases y pisos 1–9. 30 000 peleas, unos 7 segundos.
- **Resultado:** `q_table_enemigo.pkl` y `entrenamiento_enemigo.png`. Frente al enemigo que solo ataca, el entrenado gana 5–8 puntos porcentuales más de peleas en todos los estilos.
- **En el juego:** `aventura.py` carga `q_table_enemigo.pkl` y el enemigo **sigue aprendiendo durante la partida** (`APRENDE_EN_JUEGO`), adaptándose a tu forma de jugar. Limitación: lo aprendido en una partida no se guarda al cerrarla.

## Reproducir
```
python train_enemigo.py   # entrena al enemigo
python aventura.py        # juega contra el enemigo entrenado
```
