from pathlib import Path

import pytest

from run import process
from src.extrair import Item
from src.llm import Cell, compare
from tests.gabarito import esperado

PDF = Path(__file__).parent.parent / "entrada" / "tabela_exemplo.pdf"


@pytest.fixture(scope="module")
def items():
    return process(str(PDF))[0]


def chave(i):
    return (i.codigo, i.grupo or i.variacao.split(" | ")[-1])


def por(items, code, var):
    return next(i for i in items if chave(i) == (code, var))


def test_cada_celula_igual_ao_gabarito(items):
    obtido = {}
    for i in items:
        obtido[chave(i)] = {"indisponivel": "—", "sob_consulta": "consulta"}.get(
            i.status, i.preco_promocional or i.preco_impresso)
    assert len(items) == len(obtido) == 104
    assert obtido == esperado()


def test_status(items):
    st = [i.status for i in items]
    assert (st.count("ok"), st.count("indisponivel"), st.count("sob_consulta")) == (100, 2, 2)
    assert all(i.preco_vigente is None for i in items if i.status != "ok")


def test_armadilhas(items):
    assert por(items, "JAT-02", "Grade 2").revisar
    cam = por(items, "CAM-01", "Couro")
    assert (cam.preco_impresso, cam.preco_vigente, cam.revisar) == (7490, 7940, True)
    ale = por(items, "ALE-65", "Freijó")
    assert (ale.preco_impresso, ale.preco_vigente, ale.preco_futuro, ale.validade) == (1650, 1390, 1650, "31/01/2027")
    qua = por(items, "QUA-45", "Travertino")
    assert qua.validade == "31/03/2027" and qua.revisar
    assert all(i.revisar for i in items if i.pagina == 5)


def test_comparacao_com_llm_sinaliza_divergencia():
    a = Item("AAA-01", "x", "v", "", 1, "texto", "10,00", preco_impresso=10.0)
    b = Item("AAA-02", "x", "v", "", 1, "texto", "20,00", preco_impresso=20.0)
    sobra = compare([a, b], [Cell(codigo="AAA-01", variacao="v", preco_como_impresso="10,00"),
                             Cell(codigo="AAA-02", variacao="v", preco_como_impresso="200,00")])
    assert not a.revisar and b.revisar and sobra == [("AAA-02", 200.0)]
