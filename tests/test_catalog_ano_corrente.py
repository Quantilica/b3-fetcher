"""COTAHIST anual sem ano final fixo e com o ano novo pendente até o primeiro pregão."""

from __future__ import annotations

import ast
import datetime as dt
from pathlib import Path

from b3_fetcher import catalog
from b3_fetcher.catalog import list_datasets
from b3_fetcher.constants import ANNUAL_PENDING_GRACE_DAYS, DATASET_ID, MIN_YEAR

D = dt.date


def _anos(hoje: dt.date) -> list[int]:
    return [e["year"] for e in list_datasets(DATASET_ID, today=hoje)]


def _pendentes(hoje: dt.date) -> list[int]:
    return [
        e["year"]
        for e in list_datasets(DATASET_ID, today=hoje)
        if e.get("pending_publication")
    ]


def test_catalogo_cobre_2027_e_2028_sem_editar_codigo() -> None:
    assert _anos(D(2026, 12, 23)) == list(range(MIN_YEAR, 2027))
    assert _anos(D(2027, 1, 15)) == list(range(MIN_YEAR, 2028))
    assert _anos(D(2028, 2, 1)) == list(range(MIN_YEAR, 2029))


def test_ano_novo_e_pendente_so_nos_primeiros_dias() -> None:
    # 1º de janeiro: a B3 ainda não publicou o arquivo do ano; 404 não é erro.
    assert _pendentes(D(2027, 1, 1)) == [2027]
    assert _pendentes(D(2027, 1, 15)) == [2027]
    ultimo_dia = D(2027, 1, 1) + dt.timedelta(days=ANNUAL_PENDING_GRACE_DAYS)
    assert _pendentes(ultimo_dia) == [2027]
    # Passada a folga, nome errado deixa de ser silêncio: 404 volta a ser erro.
    assert _pendentes(ultimo_dia + dt.timedelta(days=1)) == []
    assert _pendentes(D(2026, 12, 23)) == []


def test_entrada_do_ano_novo_mantem_o_padrao_de_nome() -> None:
    entrada = list_datasets(DATASET_ID, today=D(2027, 1, 1))[-1]
    assert entrada["id"] == "cotacaohistorica-2027"
    assert entrada["url"].endswith("/COTAHIST_A2027.zip")
    assert entrada["pending_publication"] is True


# --- guarda: nenhum literal de ano final no catálogo --------------------------------

ANO_RECENTE = 2025
"""A partir deste ano um limite literal é um ano final fixo; anos de início
(``MIN_YEAR = 1986``) e séries encerradas antes dele não disparam."""


def _literal(no: ast.expr) -> int | None:
    if isinstance(no, ast.Constant) and isinstance(no.value, int):
        return no.value
    if isinstance(no, ast.BinOp) and isinstance(no.op, ast.Add | ast.Sub):
        esq, dir_ = _literal(no.left), _literal(no.right)
        if esq is not None and dir_ is not None:
            return esq + dir_ if isinstance(no.op, ast.Add) else esq - dir_
    return None


def _anos_finais_literais(arvore: ast.AST) -> list[tuple[int, int]]:
    achados: list[tuple[int, int]] = []
    for no in ast.walk(arvore):
        if (
            isinstance(no, ast.Call)
            and isinstance(no.func, ast.Name)
            and no.func.id == "range"
            and len(no.args) >= 2
        ):
            fim = _literal(no.args[1])
            if fim is not None and fim - 1 >= ANO_RECENTE:
                achados.append((no.lineno, fim - 1))
        elif isinstance(no, ast.Assign):
            valor = _literal(no.value)
            for alvo in no.targets:
                if (
                    isinstance(alvo, ast.Name)
                    and valor is not None
                    and valor >= ANO_RECENTE
                    and any(p in alvo.id for p in ("ULTIMO", "LAST", "FIM", "END"))
                ):
                    achados.append((no.lineno, valor))
    return achados


def test_guarda_pega_ano_final_literal() -> None:
    assert _anos_finais_literais(ast.parse("a = range(1986, 2027)\nLAST_YEAR = 2026"))
    assert not _anos_finais_literais(
        ast.parse("MIN_YEAR = 1986\na = range(MIN_YEAR, hoje.year + 1)")
    )


def test_nenhum_ano_final_literal_no_catalogo() -> None:
    src = Path(catalog.__file__).parent
    problemas = {
        f"{arquivo.name}:{linha}": ano
        for arquivo in sorted(src.glob("catalog*.py"))
        for linha, ano in _anos_finais_literais(ast.parse(arquivo.read_text("utf-8")))
    }
    assert problemas == {}, f"ano final literal em catalog*.py: {problemas}"
