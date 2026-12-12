"""O conversor do lake e a coleta reconhecem os nomes da convenção do identificador.

Pastas ``derivativos-agro`` e ``indices-carteiras``; arquivo
``<pasta>_<AAAA-MM-DD>[_<índice>][@<carimbo>].<ext>``; COTAHIST diário e mensal da
coleta antiga com prefixo igual à pasta. O valor da partição ``indice=`` continua a
sigla em maiúsculas (``IBOV``): é o dado, não o identificador; só o nome do arquivo
leva o índice em kebab minúsculo.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pytest

pytest.importorskip("quantilica.analytics.lake")
pytest.importorskip("duckdb")

from b3_fetcher.catalog import list_datasets  # noqa: E402
from b3_fetcher.constants import (  # noqa: E402
    DATASET_ID,
    DERIVATIVOS_AGRO_ID,
    INDICES,
    INDICES_CARTEIRAS_ID,
)
from b3_fetcher.lake import (  # noqa: E402
    DATASET_SPECS,
    B3PathError,
    converter,
    resolve_b3_dataset,
    resolve_b3_partitions,
    superado_pelo_anual,
)
from b3_fetcher.renomeacoes import renomear  # noqa: E402
from b3_fetcher.storage import DataRepository  # noqa: E402

SIGLAS = list(INDICES)


def test_ids_do_lake_seguem_a_gramatica_e_o_alias_e_derivado() -> None:
    assert converter.datasets() == [
        DATASET_ID,
        DERIVATIVOS_AGRO_ID,
        INDICES_CARTEIRAS_ID,
    ]
    for ds in (DERIVATIVOS_AGRO_ID, INDICES_CARTEIRAS_ID):
        assert DATASET_SPECS[ds]["alias"] == ds.replace("-", "_")
    identifiers = pytest.importorskip("quantilica.core.identifiers")
    for ds in converter.datasets():
        assert identifiers.check_dataset_id(ds, source_id="b3") == []


@pytest.mark.parametrize("sigla", SIGLAS)
@pytest.mark.parametrize("carimbo", ["", "@20261104"])
def test_indices_carteiras_nome_novo_e_particao_indice_em_maiusculas(
    sigla: str, carimbo: str
) -> None:
    caminho = Path(
        f"indices-carteiras/2026/indices-carteiras_2026-11-03_{sigla.lower()}"
        f"{carimbo}.json"
    )
    assert resolve_b3_dataset(caminho) == INDICES_CARTEIRAS_ID
    # o carimbo (04/11) não é a data do dado (03/11), e o índice é a sigla do dado
    assert resolve_b3_partitions(INDICES_CARTEIRAS_ID, caminho) == {
        "indice": sigla,
        "ano": "2026",
        "mes": "11",
        "dia": "03",
    }


@pytest.mark.parametrize("carimbo", ["", "@20261029"])
def test_derivativos_agro_nome_novo(carimbo: str) -> None:
    caminho = Path(f"derivativos-agro/2026/derivativos-agro_2026-10-29{carimbo}.csv")
    assert resolve_b3_dataset(caminho) == DERIVATIVOS_AGRO_ID
    assert resolve_b3_partitions(DERIVATIVOS_AGRO_ID, caminho) == {
        "ano": "2026",
        "mes": "10",
        "dia": "29",
    }
    # sem a pasta, o prefixo do nome basta
    assert resolve_b3_dataset(Path(caminho.name)) == DERIVATIVOS_AGRO_ID


def test_indice_desconhecido_ou_ausente_no_nome_novo_e_erro() -> None:
    for nome in (
        "indices-carteiras_2026-11-03_xxxx.json",
        "indices-carteiras_2026-11-03.json",
        "indices-carteiras_2026-11-03@20261103.json",
    ):
        with pytest.raises(B3PathError, match="índice"):
            resolve_b3_partitions(INDICES_CARTEIRAS_ID, Path(nome))


def test_siglas_em_slug_minusculo_voltam_a_sigla_do_dado() -> None:
    """O slug do nome é a sigla em minúsculas: ``.upper()`` devolve a chave."""
    for sigla in SIGLAS:
        assert sigla == sigla.lower().upper()
        assert renomear(
            f"b3/indices_carteiras/2026/indices_carteiras-{sigla}-2026-11-03.json"
        ) == (
            f"b3/indices-carteiras/2026/indices-carteiras_2026-11-03_{sigla.lower()}.json"
        )


def test_cotahist_diario_e_mensal_com_prefixo_da_pasta_sao_superados_pelo_anual() -> (
    None
):
    anuais = {"2014": "20141230", "2022": "20221230"}
    diario = Path(
        "cotacaohistorica-diario/2014/"
        "cotacaohistorica-diario_2014-04-11@20140411T222000.zip"
    )
    mensal = Path(
        "cotacaohistorica-mensal/2014/"
        "cotacaohistorica-mensal_2014-01@20140201T000000.zip"
    )
    assert superado_pelo_anual(diario, anuais)
    assert superado_pelo_anual(mensal, anuais)
    # anual de carimbo anterior ao dia do arquivo ainda não o cobre
    assert not superado_pelo_anual(diario, {"2014": "20140410"})
    assert not superado_pelo_anual(diario, {"2015": "20151230"})  # outro ano


def test_o_anual_nao_e_confundido_com_diario_ou_mensal() -> None:
    anual = Path("cotacaohistorica/2022/cotacaohistorica_2022@20221230.zip")
    assert resolve_b3_dataset(anual) == DATASET_ID
    assert not superado_pelo_anual(anual, {"2022": "20221230"})


NOMES_SINTETICOS = [
    # estrutura dos nomes reais do bruto (datas e carimbos sintéticos)
    "b3/derivativos_agro/2026/derivativos_agro-2026-10-29.csv",
    "b3/derivativos_agro/2026/derivativos_agro-2026-12-31.csv",
    *(
        f"b3/indices_carteiras/2026/indices_carteiras-{sigla}-2026-11-0{d}.json"
        for sigla in SIGLAS
        for d in (3, 4)
    ),
    "b3/cotacaohistorica-diario/2014/cotacaohistorica_20140411@20140411T222000.zip",
    "b3/cotacaohistorica-diario/2023/cotacaohistorica_20230403@20230403T233100.zip",
    "b3/cotacaohistorica-mensal/2014/cotacaohistorica_201401@20140201T000000.zip",
    "b3/cotacaohistorica-mensal/2022/cotacaohistorica_202212@20221231T235800.zip",
]


@pytest.mark.parametrize("antigo", NOMES_SINTETICOS)
def test_todo_nome_que_a_regra_produz_e_aceito_pelo_lake(antigo: str) -> None:
    """O que ``renomear`` devolve tem de ser um nome que o conversor roteia."""
    novo = renomear(antigo)
    assert novo is not None
    relativo = Path(*novo.split("/")[1:])
    pasta = relativo.parts[0]
    if pasta in (DERIVATIVOS_AGRO_ID, INDICES_CARTEIRAS_ID):
        assert resolve_b3_dataset(relativo) == pasta
        partes = resolve_b3_partitions(pasta, relativo)
        assert {"ano", "mes", "dia"} <= set(partes)
        assert ("indice" in partes) == (pasta == INDICES_CARTEIRAS_ID)
    else:
        assert superado_pelo_anual(relativo, {relativo.parts[1]: "99999999"})


# --- coleta: nome gravado e leitura das datas ---------------------------------------


def test_catalogo_com_ids_na_convencao() -> None:
    deriv = list_datasets(DERIVATIVOS_AGRO_ID, today=dt.date(2026, 11, 3))[-1]
    assert deriv["id"] == "derivativos-agro_2026-11-03"
    assert deriv["group"] == deriv["dataset_id"] == DERIVATIVOS_AGRO_ID
    carteiras = list_datasets(INDICES_CARTEIRAS_ID, today=dt.date(2026, 11, 3))
    assert [e["id"] for e in carteiras][:2] == [
        "indices-carteiras_2026-11-03_ibov",
        "indices-carteiras_2026-11-03_ibrx100",
    ]
    assert {e["group"] for e in carteiras} == {INDICES_CARTEIRAS_ID}
    for antigo in ("derivativos_agro", "indices_carteiras"):
        with pytest.raises(ValueError, match="Grupo desconhecido"):
            list_datasets(antigo)


def test_coleta_grava_o_nome_novo_com_o_carimbo_da_data_do_dado(tmp_path: Path) -> None:
    repo = DataRepository(tmp_path)
    entry = {"group": DERIVATIVOS_AGRO_ID, "date": "2026-11-03", "year": 2026}
    assert repo.path_for_daily_entry(entry) == (
        tmp_path
        / "derivativos-agro"
        / "2026"
        / "derivativos-agro_2026-11-03@20261103.csv"
    )
    indice = {
        "group": INDICES_CARTEIRAS_ID,
        "date": "2026-11-03",
        "year": 2026,
        "indice": "IBRX100",
        "ext": "json",
    }
    assert repo.path_for_daily_entry(indice) == (
        tmp_path
        / "indices-carteiras"
        / "2026"
        / "indices-carteiras_2026-11-03_ibrx100@20261103.json"
    )
    # o nome gravado é o que o lake lê, com a sigla do dado na partição
    relativo = repo.path_for_daily_entry(indice).relative_to(tmp_path)
    assert resolve_b3_partitions(INDICES_CARTEIRAS_ID, relativo)["indice"] == "IBRX100"


def test_dia_ja_gravado_nao_ganha_segunda_versao(tmp_path: Path) -> None:
    """Arquivo do dia, com ou sem carimbo (o renomeado não ganha carimbo), é o do dia."""
    repo = DataRepository(tmp_path)
    pasta = tmp_path / "derivativos-agro" / "2026"
    pasta.mkdir(parents=True)
    sem_carimbo = pasta / "derivativos-agro_2026-11-02.csv"
    sem_carimbo.write_bytes(b"x")
    com_carimbo = pasta / "derivativos-agro_2026-11-03@20261103.csv"
    com_carimbo.write_bytes(b"x")
    base = {"group": DERIVATIVOS_AGRO_ID, "year": 2026}
    assert repo.path_for_daily_entry({**base, "date": "2026-11-02"}) == sem_carimbo
    assert repo.path_for_daily_entry({**base, "date": "2026-11-03"}) == com_carimbo
    novo = repo.path_for_daily_entry({**base, "date": "2026-11-04"})
    assert novo.name == "derivativos-agro_2026-11-04@20261104.csv"


def test_daily_dates_le_os_nomes_novos_e_o_manifesto(tmp_path: Path) -> None:
    pasta = tmp_path / "derivativos-agro" / "2026"
    pasta.mkdir(parents=True)
    (pasta / "derivativos-agro_2026-11-02.csv.manifest.json").write_text("{}")
    (pasta / "derivativos-agro_2026-11-03@20261103.csv").write_bytes(b"x")
    (pasta / "derivativos-agro_2026-11-04@20261104.csv.part").write_bytes(b"x")
    assert DataRepository(tmp_path).daily_dates(DERIVATIVOS_AGRO_ID) == {
        dt.date(2026, 11, 2),
        dt.date(2026, 11, 3),
    }
    pasta = tmp_path / "indices-carteiras" / "2026"
    pasta.mkdir(parents=True)
    (pasta / "indices-carteiras_2026-11-03_ibov@20261103.json").write_bytes(b"x")
    assert DataRepository(tmp_path).daily_dates(INDICES_CARTEIRAS_ID) == {
        dt.date(2026, 11, 3)
    }


def test_o_id_antigo_nao_e_mais_um_argumento_do_convert(tmp_path: Path) -> None:
    for antigo in ("derivativos_agro", "indices_carteiras"):
        res = converter.convert(tmp_path, tmp_path, datasets=[antigo])
        assert res.errors == [f"dataset desconhecido: {antigo}"]
