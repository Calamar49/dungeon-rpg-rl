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
python aventura.py     # modo Aventura jugable (el enemigo consulta la tabla Q)
```

## Cómo se usa en el juego
En `aventura.py` el enemigo carga `q_table.pkl` y elige su acción con ε = 0 (solo explota lo aprendido). Consulta el estado espejo `(0, HP enemigo, HP jugador, 0, 0)`. **Ese estado no aparece en la tabla entrenada**, así que en la práctica el enemigo siempre cae al valor por defecto (Atacar). Para que use la política aprendida habría que entrenar un agente con ese estado (un entorno donde el agente sea el enemigo).
