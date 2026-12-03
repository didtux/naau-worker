"""
El corpus: planillas REALES que llegaron y no se leían, con lo que dice el
papel transcrito a mano en `corpus/esperado.json`.

Es la vara con la que se mide cualquier cambio del lector de imágenes. Una
mejora que arregla un documento nuevo y desarma uno de éstos no es una mejora,
y sin esta prueba no hay forma de enterarse: la planilla se sigue leyendo,
sólo que con una medida corrida.

Para sumar un documento: copiarlo a `corpus/` y agregar sus filas al JSON con
el formato [código, Ø mm, cantidad, [medidas…], longitud de la pieza].
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from pdf_parser import parse_imagen

CORPUS = Path(__file__).parent / "corpus"
ESPERADO: dict[str, dict] = json.loads((CORPUS / "esperado.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module", params=sorted(ESPERADO))
def caso(request):
    nombre = request.param
    return nombre, ESPERADO[nombre], parse_imagen((CORPUS / nombre).read_bytes())


def test_se_leen_todas_las_filas(caso) -> None:
    nombre, esperado, leido = caso
    codigos = [f.code for f in leido.rows]
    assert codigos == [f[0] for f in esperado["filas"]], nombre


def test_la_unidad_de_las_medidas(caso) -> None:
    nombre, esperado, leido = caso
    assert leido.unit == esperado["unidad"], nombre


def test_cada_celda_dice_lo_que_dice_el_papel(caso) -> None:
    """Celda por celda, y con la lista de las que no coinciden a la vista."""
    nombre, esperado, leido = caso
    por_codigo = {f.code: f for f in leido.rows}
    distintas: list[str] = []
    for codigo, diametro, cantidad, medidas, largo in esperado["filas"]:
        fila = por_codigo.get(codigo)
        if fila is None:
            distintas.append(f"{codigo}: no está")
            continue
        if fila.diameter_mm != diametro:
            distintas.append(f"{codigo}: Ø {fila.diameter_mm} ≠ {diametro}")
        if fila.quantity != cantidad:
            distintas.append(f"{codigo}: cantidad {fila.quantity} ≠ {cantidad}")
        valores = [d.value for d in fila.dimensions]
        if valores != pytest.approx(medidas):
            distintas.append(f"{codigo}: medidas {valores} ≠ {medidas}")
        if fila.claimed.unit_length != pytest.approx(largo):
            distintas.append(f"{codigo}: longitud {fila.claimed.unit_length} ≠ {largo}")
    assert not distintas, f"{nombre}:\n" + "\n".join(distintas)
