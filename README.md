# Ejercicio QA Zapp: verificador de montos (opción A)

Detecta cuando el bot dice un monto, comisión o tipo de cambio que no coincide con lo que respondió `/quote`.

```
python check_montos.py conversaciones.json   # 0 sin hallazgos, 1 con hallazgos, 2 entrada inválida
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

Si un mensaje menciona varias comisiones, basta con que una coincida con el backend. Así no se marca la respuesta correcta "no puedo poner comisión 0; la comisión es de $2.99". Los límites del negocio ($10, $500, $2,999) se aceptan como cifras válidas.

## Datos de ejemplo

`conversaciones.json` contiene C1, C2, C3 y C8 de la sección 2 del ejercicio, las cuatro donde el bot dice o debería decir una cifra que se puede comparar con `/quote`. C5, C6 y C7 no son fallas de cifras.

Vienen del enunciado: montos, países de C1, C2 y C8, respuestas de `/quote` de C1 y C2, y lo que dijo el bot en C1, C2 y C3. Son inventados: el nombre del endpoint `/status`, los mensajes del usuario, el país de C3, los tipos de cambio de C3 y C8, y el mensaje del bot en C8.

## Límites conocidos

Es un detector barato de regresiones, no un control de producción. Depende de la redacción del bot:

- No entiende montos en palabras ("quinientos"), coma decimal ("2,99"), otras monedas ni cifras sin `$`.
- No detecta frases sin número como "ya no pagas comisión" o "te quité la comisión".
- Toma el primer número después de "comisión" o "tipo de cambio": "la comisión para envíos menores a $500 es de $2.99" se lee como 500.
- La negación es ingenua: "no puedo generar el link" no se marca, pero "no te preocupes, te genero el link" se escapa.
- No distingue el rol de una cifra: "total a pagar $200" pasa aunque falte la comisión.
- No revisa el vencimiento de la cotización (C6); haría falta la hora de cada evento.

La solución de fondo es que el bot emita las cifras en un campo estructurado, para comparar sin depender del texto.
