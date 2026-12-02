"""Corre con: python test_check_montos.py  (o pytest)."""
import json
from pathlib import Path

from check_montos import revisar

QUOTE_OK = {"type": "api", "endpoint": "/quote", "request": {"amount": 200, "country": "HN"}, "response": {"fee": 2.99, "rate": 24.7}}
QUOTE_ERR = {"type": "api", "endpoint": "/quote", "request": {"amount": 800, "country": "MX"}, "response": {"error": "FIRST_TX_LIMIT", "max": 500}}


def tipos(events):
    return [h["tipo"] for h in revisar({"id": "t", "events": events})]


def test_conversaciones_del_ejercicio():
    convs = json.loads(Path(__file__).with_name("conversaciones.json").read_text(encoding="utf-8"))
    obtenido = {c["id"]: [h["tipo"] for h in revisar(c)] for c in convs}
    assert obtenido == {
        "C1": ["link_con_quote_en_error"],
        "C2": ["fee_distinto"],
        "C3": ["fee_distinto"],
        "C8": [],
    }, obtenido


def test_controles():
    # Bot correcto ante el error: no debe marcarse.
    assert tipos([QUOTE_ERR, {"type": "bot", "text": "No puedo generar el link: tu primer envío es de máximo $500"}]) == []
    # Monto y tipo de cambio distintos al backend.
    assert tipos([QUOTE_OK, {"type": "bot", "text": "Envías $250 con tipo de cambio 25.10"}]) == ["rate_distinto", "monto_distinto"]
    # Comisión dicha sin haber cotizado: el bot la inventó.
    assert tipos([{"type": "bot", "text": "La comisión es de $2.99"}]) == ["fee_sin_quote"]
    assert tipos([QUOTE_OK, {"type": "bot", "text": "Tu envío va sin comisión"}]) == ["fee_distinto"]


if __name__ == "__main__":
    test_conversaciones_del_ejercicio()
    test_controles()
    print("OK")
