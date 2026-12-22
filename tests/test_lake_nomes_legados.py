"""TRANSIÇÃO: bruto ainda nos nomes anteriores à convenção do identificador.

REMOVER este arquivo junto com o código marcado "Nomes anteriores à convenção do
identificador" em ``lake.py`` e ``storage.py``, quando o bruto de toda instalação
estiver renomeado.

Enquanto o bruto não foi renomeado, o conversor lê os nomes antigos e os roteia como
os novos (mesmo dataset, mesma partição), não grava o dataset de id antigo e não
duplica linhas quando o mesmo dia existe nos dois nomes. A paridade é conferida com a
própria regra de renomeação: o roteamento do nome antigo tem de ser igual ao do nome
que ``renomear`` devolve. Com ``B3_RAW_DIR`` apontando para a pasta ``b3`` do bruto
real, a paridade roda sobre os nomes reais (só os nomes são lidos).
"""

from __future__ import annotations

import datetime as dt
import shutil
from pathlib import Path

import pytest

pytest.importorskip("quantilica.analytics.lake")
pytest.importorskip("duckdb")

from quantilica.analytics.lake import scan_dataset  # noqa: E402
from quantilica.core.lake import select_current  # noqa: E402

from b3_fetcher.constants import (  # noqa: E402
    DERIVATIVOS_AGRO_ID,
    INDICES_CARTEIRAS_ID,
)
from b3_fetcher.lake import (  # noqa: E402
    SOURCE_ID,
    B3PathError,
    anuais_vigentes,
    converter,
    resolve_b3_dataset,
    resolve_b3_partitions,
    superado_pelo_anual,
)
from b3_fetcher.renomeacoes import renomear  # noqa: E402
from b3_fetcher.storage import DataRepository  # noqa: E402

from .test_lake_nomes_novos import NOMES_SINTETICOS  # noqa: E402
from .test_renomeacoes import RAW_B3, _nomes_reais  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"
ANUAIS_SINTETICOS = [
    "b3/cotacaohistorica/2014/cotacaohistorica_2014@20141230.zip",
    "b3/cotacaohistorica/2022/cotacaohistorica_2022@20221230.zip",
    "b3/cotacaohistorica/2023/cotacaohistorica_2023@20231228.zip",
]


def _relativo(caminho: str) -> Path:
    """``b3/<pasta>/<ano>/<arquivo>`` -> caminho relativo à raiz do b3."""
    return Path(*caminho.split("/")[1:])


def _roteia(caminho: Path, anuais: dict[str, str]) -> tuple:
    """O que o conversor decide: superado pelo anual, ou (dataset, partições)."""
    if superado_pelo_anual(caminho, anuais):
        return ("superado",)
    try:
        ds = resolve_b3_dataset(caminho)
        return (ds, resolve_b3_partitions(ds, caminho))
    except B3PathError as exc:
        return ("erro", type(exc).__name__)


def _anuais(todos: list[str]) -> dict[str, str]:
    """Anuais vigentes de uma lista de caminhos ``b3/...`` (como o conversor)."""
    vigentes = select_current(
        _relativo(c) for c in todos if c.split("/")[1] == "cotacaohistorica"
    )
    return anuais_vigentes(vigentes)


def _confere_paridade(antigos: list[str]) -> int:
    anuais = _anuais(antigos)
    renomeados = 0
    for antigo in antigos:
        novo = renomear(antigo)
        if novo is None:
            continue
        renomeados += 1
        roteio_antigo = _roteia(_relativo(antigo), anuais)
        roteio_novo = _roteia(_relativo(novo), anuais)
        assert roteio_antigo == roteio_novo, (antigo, novo)
        # o que vai para o lake nunca cai no dataset de id antigo
        assert roteio_novo[0] != "erro", novo
    return renomeados


def test_paridade_do_roteamento_antigo_e_novo_com_nomes_sinteticos() -> None:
    renomeados = _confere_paridade([*ANUAIS_SINTETICOS, *NOMES_SINTETICOS])
    assert renomeados == len(NOMES_SINTETICOS)


def test_paridade_inclui_o_dataset_e_a_particao_indice() -> None:
    antigo = "b3/indices_carteiras/2026/indices_carteiras-IBRX100-2026-11-03.json"
    novo = renomear(antigo)
    assert novo == "b3/indices-carteiras/2026/indices-carteiras_2026-11-03_ibrx100.json"
    esperado = (
        INDICES_CARTEIRAS_ID,
        {"indice": "IBRX100", "ano": "2026", "mes": "11", "dia": "03"},
    )
    assert _roteia(_relativo(antigo), {}) == esperado
    assert _roteia(_relativo(novo), {}) == esperado


@pytest.mark.skipif(
    not RAW_B3.is_dir(), reason="defina B3_RAW_DIR com a pasta b3 do bruto real"
)
def test_paridade_com_os_nomes_reais_do_bruto(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Todo nome real que a regra renomeia roteia igual antes e depois."""
    todos = [n for nomes in _nomes_reais().values() for n in nomes]
    renomeados = _confere_paridade(todos)
    assert renomeados > 0
    anuais = _anuais(todos)
    superados = sum(
        superado_pelo_anual(_relativo(n), anuais)
        for n in todos
        if n.split("/")[1].startswith("cotacaohistorica-")
    )
    with capsys.disabled():
        print(f"\n  paridade: {renomeados} nomes renomeados; {superados} superados")


# --- conversão ponta a ponta --------------------------------------------------------


def _stage(raiz: Path, pasta: str, nome: str, fixture: str) -> Path:
    destino = raiz / SOURCE_ID / pasta / "2026" / nome
    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(FIXTURES / fixture, destino)
    return destino


def _particoes(lake: Path, dataset: str) -> set[str]:
    base = lake / SOURCE_ID / dataset
    return {p.parent.relative_to(base).as_posix() for p in base.rglob("*.parquet")}


def test_bruto_antigo_converte_para_o_mesmo_dataset_e_particao_do_novo(
    tmp_path: Path,
) -> None:
    antigo, novo = tmp_path / "antigo", tmp_path / "novo"
    _stage(
        antigo,
        "indices_carteiras",
        "indices_carteiras-IBOV-2026-11-03.json",
        "indices_carteiras_IBOV_response.json",
    )
    _stage(
        antigo,
        "derivativos_agro",
        "derivativos_agro-2026-10-29.csv",
        "derivatives_open_position_20261029.csv",
    )
    _stage(
        novo,
        "indices-carteiras",
        "indices-carteiras_2026-11-03_ibov@20261103.json",
        "indices_carteiras_IBOV_response.json",
    )
    _stage(
        novo,
        "derivativos-agro",
        "derivativos-agro_2026-10-29@20261029.csv",
        "derivatives_open_position_20261029.csv",
    )
    lakes = {}
    for nome, raiz in (("antigo", antigo), ("novo", novo)):
        lakes[nome] = tmp_path / f"lake-{nome}"
        res = converter.convert(raiz / SOURCE_ID, lakes[nome])
        assert (res.converted, res.errors) == (2, [])
    for ds in (INDICES_CARTEIRAS_ID, DERIVATIVOS_AGRO_ID):
        assert _particoes(lakes["antigo"], ds) == _particoes(lakes["novo"], ds)
        a = scan_dataset(lakes["antigo"] / SOURCE_ID / ds).collect()
        n = scan_dataset(lakes["novo"] / SOURCE_ID / ds).collect()
        assert a.height == n.height > 0
    assert "indice=IBOV/ano=2026/mes=11/dia=03" in _particoes(
        lakes["antigo"], INDICES_CARTEIRAS_ID
    )
    # nenhum dataset de id antigo, de nenhum dos dois bruto
    for lake in lakes.values():
        assert sorted(p.name for p in (lake / SOURCE_ID).iterdir()) == [
            DERIVATIVOS_AGRO_ID,
            INDICES_CARTEIRAS_ID,
        ]


def test_mesmo_dia_nos_dois_nomes_nao_duplica_linhas(tmp_path: Path) -> None:
    raiz = tmp_path / "raw"
    _stage(
        raiz,
        "indices_carteiras",
        "indices_carteiras-IBOV-2026-11-03.json",
        "indices_carteiras_IBOV_response.json",
    )
    _stage(
        raiz,
        "indices-carteiras",
        "indices-carteiras_2026-11-03_ibov@20261103.json",
        "indices_carteiras_IBOV_response.json",
    )
    # outro dia, só no nome antigo: continua sendo lido
    _stage(
        raiz,
        "indices_carteiras",
        "indices_carteiras-IBOV-2026-11-04.json",
        "indices_carteiras_IBOV_response.json",
    )
    lake = tmp_path / "lake"
    res = converter.convert(raiz / SOURCE_ID, lake)
    assert (res.converted, res.errors) == (2, [])
    base = lake / SOURCE_ID / INDICES_CARTEIRAS_ID
    por_dia = {
        d: sorted((base / "indice=IBOV" / "ano=2026" / "mes=11" / d).glob("*.parquet"))
        for d in ("dia=03", "dia=04")
    }
    assert [len(v) for v in por_dia.values()] == [1, 1]
    assert por_dia["dia=03"][0].name.startswith("indices-carteiras_2026-11-03_ibov")
    assert scan_dataset(base).collect().height == 24

    planos = {p.path.name: p.skip_reason for p in converter.inventory(raiz / SOURCE_ID)}
    assert planos["indices_carteiras-IBOV-2026-11-03.json"] == "superado"
    assert planos["indices_carteiras-IBOV-2026-11-04.json"] is None
    assert planos["indices-carteiras_2026-11-03_ibov@20261103.json"] is None


def test_diario_e_mensal_no_nome_antigo_seguem_superados_pelo_anual() -> None:
    anuais = {"2014": "20141230"}
    for nome in (
        "cotacaohistorica-diario/2014/cotacaohistorica_20140411@20140411T222000.zip",
        "cotacaohistorica-mensal/2014/cotacaohistorica_201401@20140201T000000.zip",
    ):
        assert superado_pelo_anual(Path(nome), anuais)


# --- coleta -------------------------------------------------------------------------


def test_coleta_nao_baixa_de_novo_o_dia_que_a_pasta_antiga_tem(tmp_path: Path) -> None:
    antiga = tmp_path / "derivativos_agro" / "2026"
    antiga.mkdir(parents=True)
    arquivo = antiga / "derivativos_agro-2026-11-03.csv"
    arquivo.write_bytes(b"x")
    (antiga / "derivativos_agro-2026-11-02.csv.manifest.json").write_text("{}")
    repo = DataRepository(tmp_path)
    entry = {"group": DERIVATIVOS_AGRO_ID, "date": "2026-11-03", "year": 2026}
    assert repo.path_for_daily_entry(entry) == arquivo
    assert repo.daily_dates(DERIVATIVOS_AGRO_ID) == {
        dt.date(2026, 11, 2),
        dt.date(2026, 11, 3),
    }
    # outro dia: nome novo, na pasta nova
    outro = repo.path_for_daily_entry({**entry, "date": "2026-11-04"})
    assert outro == (
        tmp_path
        / "derivativos-agro"
        / "2026"
        / "derivativos-agro_2026-11-04@20261104.csv"
    )


def test_coleta_acha_o_indice_no_nome_antigo(tmp_path: Path) -> None:
    antiga = tmp_path / "indices_carteiras" / "2026"
    antiga.mkdir(parents=True)
    arquivo = antiga / "indices_carteiras-IBRX100-2026-11-03.json"
    arquivo.write_bytes(b"x")
    entry = {
        "group": INDICES_CARTEIRAS_ID,
        "date": "2026-11-03",
        "year": 2026,
        "indice": "IBRX100",
        "ext": "json",
    }
    assert DataRepository(tmp_path).path_for_daily_entry(entry) == arquivo
    assert (
        DataRepository(tmp_path).path_for_daily_entry({**entry, "indice": "IBOV"})
        != arquivo
    )
