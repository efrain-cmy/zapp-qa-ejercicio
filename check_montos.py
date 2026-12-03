"""Detecta cuando el bot dice un monto, comision o tipo de cambio distinto al de /quote.

Uso: python check_montos.py conversaciones.json
Codigos de salida: 0 sin hallazgos, 1 con hallazgos, 2 entrada invalida.
"""
import json
import re
import sys

NUM = r"(\d[\d,]*(?:\.\d+)?)"
# ponytail: extraccion por regex y palabra clave, depende de la redaccion. No
# entiende montos en palabras, coma decimal, otras monedas ni "ya no pagas
# comision". Si se queda corto: que el bot emita las cifras en un campo
# estructurado, o un extractor LLM.
FEE = re.compile(r"comisi[oó]n[^\d\n]{0,25}?" + NUM, re.I)
SIN_FEE = re.compile(r"sin comisi[oó]n", re.I)
RATE = re.compile(r"tipo de cambio[^\d\n]{0,25}?" + NUM, re.I)
MONTO = re.compile(r"\$\s?" + NUM)
LINK = re.compile(r"\b(link|enlace)\b", re.I)
REGLAS = (10, 500, 2999)  # limites del negocio que el bot puede citar


def num(s):
    return float(s.replace(",", ""))


def igual(a, b):
    return abs(a - b) < 0.005


def revisar(conv):
    """Devuelve los hallazgos de una conversacion. Cada mensaje del bot se
    compara contra el ultimo /quote anterior a ese mensaje."""
    hallazgos, quote = [], None
    for i, ev in enumerate(conv["events"]):
        if ev["type"] == "api":
            if ev["endpoint"] == "/quote":
                quote = ev
            continue
        if ev["type"] != "bot":
            continue

        def h(tipo, detalle):
            hallazgos.append({"conv": conv["id"], "evento": i, "tipo": tipo, "detalle": detalle})

        texto = ev["text"]
        resp = quote["response"] if quote else None
        en_error = bool(resp) and "error" in resp
        ok = resp if resp and not en_error else None

        # ponytail: negacion ingenua. "no puedo generar el link" no se marca,
        # pero "no te preocupes, te genero el link" se escapa.
        if en_error and LINK.search(texto) and not re.search(r"\bno\b", texto, re.I):
            montos = [num(m.group(1)) for m in MONTO.finditer(texto)]
            tope = resp.get("max")
            # Ofrecer el link por el tope permitido es la respuesta correcta.
            if not (montos and tope is not None and all(igual(m, tope) for m in montos)):
                h("link_con_quote_en_error", f"/quote devolvio {resp['error']} y el bot ofrece el link")

        # Todas las menciones de comision y tipo de cambio. Basta con que una
        # coincida con el backend: "no puedo poner comision 0; es de $2.99" es correcto.
        dichos = {"fee": [], "rate": []}
        if SIN_FEE.search(texto):
            dichos["fee"].append(0.0)
            texto = SIN_FEE.sub(" ", texto)
        for campo, rx in (("fee", FEE), ("rate", RATE)):
            dichos[campo] += [num(m.group(1)) for m in rx.finditer(texto)]
            texto = rx.sub(" ", texto)  # para no contarlas otra vez como monto

        for campo, vals in dichos.items():
            if not vals:
                continue
            if not ok:
                h(f"{campo}_sin_quote", f"bot dijo {campo}={vals} sin un /quote valido que lo respalde")
            elif not any(igual(v, ok[campo]) for v in vals):
                h(f"{campo}_distinto", f"bot dijo {campo}={vals}, /quote dice {ok[campo]}")

        if ok:
            monto = quote["request"]["amount"]
            # Cifras en $ que el bot puede decir: monto, comision, total, monto
            # recibido y los limites del negocio.
            validos = (monto, ok["fee"], monto + ok["fee"], monto * ok["rate"], *REGLAS)
            for m in MONTO.finditer(texto):
                if not any(igual(num(m.group(1)), v) for v in validos):
                    h("monto_distinto", f"bot dijo ${m.group(1)}, no coincide con /quote (monto {monto})")
    return hallazgos


def main(ruta):
    sys.stdout.reconfigure(encoding="utf-8")
    with open(ruta, encoding="utf-8") as f:
        convs = json.load(f)
    hallazgos = [h for c in convs for h in revisar(c)]
    for h in hallazgos:
        print(f"{h['conv']} evento {h['evento']} [{h['tipo']}] {h['detalle']}")
    print(f"{len(convs)} conversaciones, {len(hallazgos)} hallazgos")
    return 1 if hallazgos else 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1]))
    except (IndexError, KeyError, TypeError, ValueError, OSError) as e:
        # Un dato roto no debe confundirse con "hay hallazgos" en CI.
        print(f"ERROR de entrada: {e!r}", file=sys.stderr)
        sys.exit(2)
