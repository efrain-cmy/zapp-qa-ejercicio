# Ejercicio QA Zapp: verificador de montos (opción A)

Detecta cuando el bot dice un monto, comisión o tipo de cambio que no coincide con lo que respondió `/quote`.

```
python check_montos.py conversaciones.json   # sale con código 1 si hay hallazgos
python test_check_montos.py                  # o pytest
```

Solo usa la librería estándar de Python 3.

## Qué revisa

Cada mensaje del bot se compara contra el último `/quote` anterior a ese mensaje.

| Hallazgo | Significado |
|---|---|
| `fee_distinto`, `rate_distinto`, `monto_distinto` | El bot dijo una cifra distinta a la del backend |
| `fee_sin_quote`, `rate_sin_quote` | El bot dijo comisión o tipo de cambio sin un `/quote` válido: lo inventó |
| `link_con_quote_en_error` | `/quote` devolvió error y el bot ofrece el link de todos modos |

Resultado con los datos de ejemplo: C1 (`link_con_quote_en_error`), C2 y C3 (`fee_distinto`), C8 limpia.

## Datos de ejemplo

`conversaciones.json` contiene C1, C2, C3 y C8 de la sección 2 del ejercicio, que son las que tienen respuesta de `/quote`. Supuestos: el nombre del endpoint `/status`, el texto exacto de los mensajes del usuario y los tipos de cambio de C3 y C8 no vienen en el material y son inventados.

## Límites conocidos

- La extracción es por regex y palabra clave: no entiende montos en palabras ("quinientos"), coma decimal ("2,99") ni otras monedas.
- Toma solo la primera comisión y el primer tipo de cambio de cada mensaje.
- La negación es ingenua: "no puedo generar el link" no se marca, pero no entiende frases más complejas.
- No revisa el vencimiento de la cotización (C6); haría falta la hora de cada evento.

El siguiente paso natural es que el bot emita las cifras en un campo estructurado, para comparar sin depender del texto.
