"""Regra de renomeação do bruto da B3 (convenção do identificador)."""

from __future__ import annotations

import os
import re
from pathlib import Path

import pytest

from b3_fetcher.renomeacoes import PASTAS, renomear

RAW_B3 = Path(os.environ.get("B3_RAW_DIR", "dados-reais-indisponiveis"))
FILENAME = re.compile(
    r"^(?P<pasta>[a-z0-9]+(?:-[a-z0-9]+)*)_(?P<token>\d{4}-\d{2}(?:-\d{2})?)"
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


def test_cotacaohistorica_diario_ganha_prefixo_da_pasta_e_token_com_hifens() -> None:
    assert (
        renomear(
            "b3/cotacaohistorica-diario/2014/cotacaohistorica_20140411@20140411T222000.zip"
        )
        == "b3/cotacaohistorica-diario/2014/"
        "cotacaohistorica-diario_2014-04-11@20140411T222000.zip"
    )
    # sem carimbo: o rename não inventa um
    assert (
        renomear("b3/cotacaohistorica-diario/2022/cotacaohistorica_20220103.zip")
        == "b3/cotacaohistorica-diario/2022/cotacaohistorica-diario_2022-01-03.zip"
    )


def test_cotacaohistorica_mensal_nao_confirmado_formato_provavel() -> None:
    """Formato do mensal NÃO confirmado no bruto real (só caso sintético)."""
    assert (
        renomear("b3/cotacaohistorica-mensal/2022/cotacaohistorica_202203@20220401.zip")
        == "b3/cotacaohistorica-mensal/2022/cotacaohistorica-mensal_2022-03@20220401.zip"
    )
    assert (
        renomear(
            "b3/cotacaohistorica-mensal/2023/cotacaohistorica_202304@20230501T000000.zip"
        )
        == "b3/cotacaohistorica-mensal/2023/"
        "cotacaohistorica-mensal_2023-04@20230501T000000.zip"
    )


def test_cotacaohistorica_diario_e_mensal_ja_na_convencao_nao_mudam() -> None:
    assert (
        renomear(
            "b3/cotacaohistorica-diario/2014/"
            "cotacaohistorica-diario_2014-04-11@20140411T222000.zip"
        )
        is None
    )
    assert (
        renomear(
            "b3/cotacaohistorica-mensal/2022/cotacaohistorica-mensal_2022-03@20220401.zip"
        )
        is None
    )


@pytest.mark.parametrize(
    "caminho",
    [
        # diário com token de mensal e o inverso
        "b3/cotacaohistorica-diario/2022/cotacaohistorica_202201@20220201.zip",
        "b3/cotacaohistorica-mensal/2022/cotacaohistorica_20220103@20220103.zip",
        # data impossível
        "b3/cotacaohistorica-diario/2022/cotacaohistorica_20221301@20221301.zip",
        "b3/cotacaohistorica-diario/2022/cotacaohistorica_20220132@20220201.zip",
        "b3/cotacaohistorica-mensal/2022/cotacaohistorica_202213@20220201.zip",
        # nome, profundidade e prefixo fora do padrão
        "b3/cotacaohistorica-diario/2022/outro_20220103@20220103.zip",
        "b3/cotacaohistorica-diario/2022/cotacaohistorica-mensal_2022-01-03.zip",
        "b3/cotacaohistorica-diario/cotacaohistorica_20220103@20220103.zip",
        "b3/cotacaohistorica-diario/2022/01/cotacaohistorica_20220103@20220103.zip",
        "b3/cotacaohistorica-diario/LEIAME.md",
        "b3/cotacaohistorica-mensal/2022/cotacaohistorica_202203@20220401.zip.manifest.json",
    ],
)
def test_cotacaohistorica_diario_e_mensal_fora_do_padrao_e_erro(caminho: str) -> None:
    with pytest.raises(ValueError, match="fora do padrão"):
        renomear(caminho)


def test_cotacaohistorica_anual_e_outras_pastas_seguem_none() -> None:
    assert (
        renomear("b3/cotacaohistorica/2022/cotacaohistorica_2022@20221230.zip") is None
    )
    assert renomear("b3/cotacaohistorica-diario") is None
    assert renomear("b3/cotacaohistorica-diarios/2022/x.zip") is None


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


def _nomes_reais() -> dict[str, list[str]]:
    """Os nomes do bruto por pasta de 1º nível, sem supor a lista de pastas."""
    por_pasta: dict[str, set[str]] = {}
    for p in RAW_B3.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(RAW_B3.parent).as_posix().removesuffix(".manifest.json")
        por_pasta.setdefault(rel.split("/")[1], set()).add(rel)
    return {pasta: sorted(nomes) for pasta, nomes in sorted(por_pasta.items())}


@pytest.mark.skipif(
    not RAW_B3.is_dir(), reason="defina B3_RAW_DIR com a pasta b3 do bruto real"
)
def test_nomes_reais_do_bruto(capsys: pytest.CaptureFixture[str]) -> None:
    """Todas as pastas do bruto real: nenhum nome fora do padrão, nenhum par colidindo,
    todo nome novo na gramática do identificador e com o prefixo igual à pasta."""
    identifiers = pytest.importorskip("quantilica.core.identifiers")
    renames = pytest.importorskip("quantilica.core.renames")
    from quantilica.core.lake import file_key

    por_pasta = _nomes_reais()
    assert por_pasta, "nenhuma pasta no bruto"
    todos = {n for nomes in por_pasta.values() for n in nomes}
    pares: dict[str, str] = {}
    contagens: dict[str, tuple[int, int]] = {}
    for pasta, nomes in por_pasta.items():
        mudam = 0
        for antigo in nomes:
            novo = renomear(antigo)  # ValueError = nome real fora do padrão
            if novo is None:
                continue
            pares[antigo] = novo
            mudam += 1
        contagens[pasta] = (len(nomes), mudam)
    with capsys.disabled():
        print()
        for pasta, (total, mudam) in contagens.items():
            print(f"  b3/{pasta}: {total} nome(s), {mudam} renomeado(s)")
    assert pares, "nenhum arquivo legado encontrado"
    # nenhum par colidindo e nenhum novo igual a um nome já existente
    assert len(set(pares.values())) == len(pares)
    assert not set(pares.values()) & todos
    # o que não muda já está na convenção (ou é o anual, que a convenção mantém)
    for antigo in sorted(todos - set(pares)):
        partes = antigo.split("/")
        assert partes[1] == "cotacaohistorica" or FILENAME.match(partes[-1]), antigo
    for antigo, novo in pares.items():
        partes = novo.split("/")
        assert len(partes) == 4 and partes[0] == "b3"
        pasta, nome = partes[1], partes[3]
        assert identifiers.check_dataset_id(pasta, source_id="b3") == []
        achado = FILENAME.match(nome)
        assert achado is not None, novo
        assert achado["pasta"] == pasta  # prefixo = pasta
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
