"""Las reglas de rótulos que trajeron las planillas del corpus, una por una."""

from __future__ import annotations

from fastapi.testclient import TestClient

from pdf_parser import diametro_por_peso, mapear_columnas, parse_celdas


def test_los_corchetes_son_la_unidad_y_la_unidad_no_impide_el_nombre() -> None:
    c = mapear_columnas(["pos", "[mm]", "a[cm]", "b[cm]]", "longitud\nparcial\n[m]", "longitud\ntotal[m]"])
    assert c.mapped["diameter"] == 1
    assert c.mapped["unit_length"] == 4
    assert c.mapped["total_length"] == 5
    assert c.dimension_columns == {"a": 2, "b": 3}


def test_mc_mm_y_long_des() -> None:
    c = mapear_columnas(["Mc", "TIPO", "mm", "No.", "a", "b", "Long.\nDes(m)"])
    assert c.mapped["code"] == 0
    assert c.mapped["type_code"] == 1
    assert c.mapped["diameter"] == 2
    assert c.mapped["quantity"] == 3
    assert c.mapped["unit_length"] == 6


def test_una_celda_con_letras_pegadas_toma_la_que_sigue() -> None:
    c = mapear_columnas(["pos", "a[cm]", "b[cm]", "c[cm]", "d[cm]", "d[cm]]e[cm]|f[cm]", "f[cm]"])
    assert c.dimension_columns == {"a": 1, "b": 2, "c": 3, "d": 4, "e": 5, "f": 6}


def test_el_peso_por_metro_dice_el_diametro() -> None:
    assert diametro_por_peso(0.22) == 6
    assert diametro_por_peso(0.39) == 8
    assert diametro_por_peso(0.89) == 12
    assert diametro_por_peso(0.00888) == 12  # kg/cm
    assert diametro_por_peso(0.5) is None
    assert diametro_por_peso(None) is None


MATRIZ = [
    ["PLANILLA", None, None, None, None, None, None],
    ["pos", "Ø [mm]", "Nº barras", "a [cm]", "b [cm]", "longitud parcial [m]", "longitud total [m]"],
    ["1", "8", "8", "345", "", "3.45", "27.6"],
    ["2", "6", "9", "210", "", "2.10", "18.9"],
    ["3", "6", "13", "120", "", "1.20", "15.6"],
]


def test_nro_de_barras_que_es_la_cantidad_y_fuente_ai() -> None:
    leido = parse_celdas([MATRIZ], ["aviso del modelo"])
    assert leido.source == "ai"
    assert [f.quantity for f in leido.rows] == [8, 9, 13]
    assert leido.rows[0].claimed.bars is None
    assert any("CANTIDAD" in w for w in leido.warnings)
    assert "aviso del modelo" in leido.warnings


def test_parse_cells_por_http(monkeypatch) -> None:
    monkeypatch.setenv("NAAU_WORKER_TOKEN", "t" * 40)
    import main

    cliente = TestClient(main.app)
    r = cliente.post("/parse/cells", json={"tables": [MATRIZ]}, headers={"X-Worker-Token": "t" * 40})
    assert r.status_code == 200, r.text
    assert r.json()["source"] == "ai"
    assert len(r.json()["rows"]) == 3

    sin_token = cliente.post("/parse/cells", json={"tables": [MATRIZ]})
    assert sin_token.status_code == 401

    vacia = cliente.post("/parse/cells", json={"tables": [[["nada"]]]}, headers={"X-Worker-Token": "t" * 40})
    assert vacia.status_code == 422
