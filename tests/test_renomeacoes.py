"""Regra de renomeação do bruto da B3 (convenção do identificador, lote 0)."""

from __future__ import annotations

import os
import re
from pathlib import Path

import pytest

from b3_fetcher.renomeacoes import PASTAS, renomear

RAW_B3 = Path(os.environ.get("B3_RAW_DIR", "/mnt/hd4tb/raw/b3"))
FILENAME = re.compile(
    r"^(?P<pasta>[a-z0-9]+(?:-[a-z0-9]+)*)_(?P<token>\d{4}-\d{2}-\d{2})"
    r"(?:_(?P<slug>[a-z0-9]+(?:-[a-z0-9]+)*))?(?:@\d{8}(?:T\d{6})?)?\.[a-z0-9]+$"
)


def test_derivativos_agro_diario_sem_carimbo() -> None:
    assert (
        renomear("b3/derivativos_agro/2026/derivativos_agro-2026-11-18.csv")
        == "b3/derivativos-agro/2026/derivativos-agro_2026-11-18.csv"
    )


def test_indices_carteiras_vira_slug() -> None:
    assert (
        renomear("b3/indices_carteiras/2026/indices_carteiras-IBRX100-2026-11-04.json")
        == "b3/indices-carteiras/2026/indices-carteiras_2026-11-04_ibrx100.json"
    )


def test_carimbo_existente_e_mantido_e_o_ausente_nao_nasce() -> None:
    assert (
        renomear("b3/derivativos_agro/2026/derivativos_agro-2026-11-18@20261119.csv")
        == "b3/derivativos-agro/2026/derivativos-agro_2026-11-18@20261119.csv"
    )
    novo = renomear("b3/indices_carteiras/2026/indices_carteiras-IBOV-2026-11-04.json")
    assert novo is not None and "@" not in novo


def test_cotacaohistorica_ja_conforma() -> None:
    assert (
        renomear("b3/cotacaohistorica/2026/cotacaohistorica_2026@20261118.zip") is None
    )
    assert (
        renomear("b3/cotacaohistorica/2024/cotacaohistorica_2024@20240102.zip") is None
    )


def test_idempotente_e_ignora_o_que_nao_e_do_b3() -> None:
    assert renomear("b3/derivativos-agro/2026/derivativos-agro_2026-11-18.csv") is None
    assert (
        renomear("ibge/derivativos_agro/2026/derivativos_agro-2026-11-18.csv") is None
    )
    assert renomear("b3/_documentacao/derivativos-agro/dicionario.md") is None
    assert renomear("b3/derivativos_agro") is None


@pytest.mark.parametrize(
    "caminho",
    [
        "b3/derivativos_agro/2026/derivativos_agro-18-11-2026.csv",
        "b3/derivativos_agro/2026/outro-2026-11-18.csv",
        "b3/indices_carteiras/2026/indices_carteiras-2026-11-18.json",
    ],
)
def test_nome_desconhecido_em_pasta_legada_e_erro(caminho: str) -> None:
    with pytest.raises(ValueError, match="fora do padrão"):
        renomear(caminho)


@pytest.mark.parametrize(
    "caminho",
    [
        "b3/derivativos_agro/arquivo.csv",
        "b3/derivativos_agro/2026/extra/derivativos_agro-2026-11-18.csv",
        "b3/indices_carteiras/2026/11/indices_carteiras-IBOV-2026-11-04.json",
        "b3/indices_carteiras/LEIAME.md",
        "b3/derivativos_agro/2026/derivativos_agro-2026-11-18.csv.manifest.json",
    ],
)
def test_qualquer_profundidade_sob_pasta_legada_fora_do_padrao_e_erro(
    caminho: str,
) -> None:
    with pytest.raises(ValueError, match="fora do padrão"):
        renomear(caminho)


def test_resolve_pelo_protocolo_do_core() -> None:
    renames = pytest.importorskip("quantilica.core.renames")
    got = renames.resolve(
        renomear, "b3/indices_carteiras/2026/indices_carteiras-IDIV-2026-11-04.json"
    )
    assert got == renames.Renomeacao(
        "b3/indices-carteiras/2026/indices-carteiras_2026-11-04_idiv.json",
        "indices-carteiras",
    )
    assert (
        renames.resolve(
            renomear, "b3/cotacaohistorica/2026/cotacaohistorica_2026@20261118.zip"
        )
        is None
    )


def test_pastas_novas_seguem_a_gramatica_do_id() -> None:
    identifiers = pytest.importorskip("quantilica.core.identifiers")
    for nova in PASTAS.values():
        assert identifiers.check_dataset_id(nova, source_id="b3") == []


def _nomes_reais() -> list[str]:
    return sorted(
        p.relative_to(RAW_B3.parent).as_posix().removesuffix(".manifest.json")
        for p in RAW_B3.rglob("*.manifest.json")
    )


@pytest.mark.skipif(not RAW_B3.is_dir(), reason="bruto real do b3 indisponível")
def test_nomes_reais_do_bruto() -> None:
    identifiers = pytest.importorskip("quantilica.core.identifiers")
    renames = pytest.importorskip("quantilica.core.renames")
    from quantilica.core.lake import file_key

    nomes = _nomes_reais()
    assert len(nomes) > 0
    pares = {}
    for antigo in nomes:
        novo = renomear(antigo)
        if novo is None:
            assert antigo.startswith("b3/cotacaohistorica/"), antigo
            continue
        pares[antigo] = novo
    assert pares, "nenhum arquivo legado encontrado"
    # nenhum par colidindo e nenhum novo igual a um nome já existente
    assert len(set(pares.values())) == len(pares)
    assert not set(pares.values()) & set(nomes)
    for antigo, novo in pares.items():
        partes = novo.split("/")
        assert len(partes) == 4 and partes[0] == "b3"
        pasta, nome = partes[1], partes[3]
        assert identifiers.check_dataset_id(pasta, source_id="b3") == []
        achado = FILENAME.match(nome)
        assert achado is not None, novo
        assert achado["pasta"] == pasta
        assert file_key(nome) == identifiers.entry_id(
            pasta, achado["token"], achado["slug"]
        )
        assert renomear(novo) is None  # idempotente
        got = renames.resolve(renomear, antigo)
        assert got is not None and got.dataset_id == pasta


def test_ponto_de_entrada_declarado_no_pyproject() -> None:
    import tomllib

    raiz = Path(__file__).resolve().parents[1]
    dados = tomllib.loads((raiz / "pyproject.toml").read_text(encoding="utf-8"))
    pontos = dados["project"]["entry-points"]["quantilica.renomeacoes"]
    assert pontos == {"b3": "b3_fetcher.renomeacoes:renomear"}
