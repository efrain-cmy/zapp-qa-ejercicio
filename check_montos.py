"""Detecta cuando el bot dice un monto, comision o tipo de cambio distinto al de /quote.

Uso: python check_montos.py conversaciones.json
Sale con codigo 1 si hay hallazgos (sirve como gate en CI).
"""
import json
import re
import sys

NUM = r"(\d[\d,]*(?:\.\d+)?)"
# ponytail: extraccion por regex y palabra clave. No entiende montos en palabras
# ("quinientos"), coma decimal ("2,99") ni otras monedas. Si se queda corto:
# que el bot emita los valores en un campo estructurado, o un extractor LLM.
FEE = re.compile(r"comisi[oó]n[^\d\n]{0,25}?" + NUM, re.I)
SIN_FEE = re.compile(r"sin comisi[oó]n", re.I)
RATE = re.compile(r"tipo de cambio[^\d\n]{0,25}?" + NUM, re.I)
MONTO = re.compile(r"\$\s?" + NUM)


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
        # pero una frase rara con "no" y "link" podria escaparse.
        if en_error and "link" in texto.lower() and not re.search(r"\bno\b", texto, re.I):
            h("link_con_quote_en_error", f"/quote devolvio {resp['error']} y el bot ofrece el link")

        dichos = {}
        if SIN_FEE.search(texto):
            dichos["fee"] = 0.0
            texto = SIN_FEE.sub(" ", texto)
        for campo, rx in (("fee", FEE), ("rate", RATE)):
            m = rx.search(texto)
            if m:
                dichos[campo] = num(m.group(1))
                texto = texto[: m.start()] + " " + texto[m.end():]

        for campo, dicho in dichos.items():
            if not ok:
                h(f"{campo}_sin_quote", f"bot dijo {campo}={dicho} sin un /quote valido que lo respalde")
            elif not igual(dicho, ok[campo]):
                h(f"{campo}_distinto", f"bot dijo {campo}={dicho}, /quote dice {ok[campo]}")

        if ok:
            monto = quote["request"]["amount"]
            # Cifras en $ que el bot puede decir: monto, comision, total y monto recibido.
            validos = (monto, ok["fee"], monto + ok["fee"], monto * ok["rate"])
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
    sys.exit(main(sys.argv[1]))
