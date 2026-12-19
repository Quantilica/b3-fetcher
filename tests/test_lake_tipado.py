"""Tests for the typed Parquet of the B3 lake (column contracts)."""

from __future__ import annotations

import json
import shutil
from datetime import date
from decimal import Decimal
from importlib import resources
from pathlib import Path

import pytest

pytest.importorskip("quantilica.analytics.lake")

import pyarrow as pa  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402
from quantilica.analytics.lake import check_dataset  # noqa: E402
from quantilica.analytics.lake_nomes import (  # noqa: E402
    nome_conforma,
    tipo_logico_de_arrow,
    tipos_logicos_esperados,
)
from quantilica.analytics.schema import DataContract  # noqa: E402

from b3_fetcher.lake import (  # noqa: E402
    DATASET_SPECS,
    SOURCE_ID,
    contrato,
    converter,
)
from b3_fetcher.reader import LINE_LENGTH, _layout  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"
DATE = "date32[day]"
DEC2 = "decimal128(18, 2)"

COTAHIST = "cotacaohistorica"
# contract_version de cada dataset (cotacaohistorica subiu para 3: TPMERC com zeros).
CONTRACT_VERSION = {
    "cotacaohistorica": 3,
    "derivativos_agro": 2,
    "indices_carteiras": 3,
}
AGRO = "derivativos_agro"
INDICES = "indices_carteiras"

SCHEMAS: dict[str, dict[str, str]] = {
    COTAHIST: {
        "codigo_tipo_registro": "string",
        "data_pregao": DATE,
        "codigo_bdi": "string",
        "codigo_negociacao": "string",
        "codigo_tipo_mercado": "string",
        "nome_resumido_empresa": "string",
        "codigo_especificacao": "string",
        "prazo_termo": "string",
        "simbolo_moeda": "string",
        "valor_abertura": DEC2,
        "valor_maximo": DEC2,
        "valor_minimo": DEC2,
        "valor_medio": DEC2,
        "valor_ultimo_negocio": DEC2,
        "valor_melhor_oferta_compra": DEC2,
        "valor_melhor_oferta_venda": DEC2,
        "quantidade_negocios": "int32",
        "quantidade_titulos_negociados": "int64",
        "valor_total_negociado": DEC2,
        "valor_exercicio": DEC2,
        "codigo_indice_correcao": "string",
        "data_vencimento": DATE,
        "fator_cotacao": "int32",
        "valor_exercicio_pontos": "decimal128(18, 6)",
        "codigo_isin": "string",
        "numero_distribuicao": "int32",
    },
    AGRO: {
        "data_posicao": DATE,
        "codigo_negociacao": "string",
        "codigo_isin": "string",
        "codigo_ativo_objeto": "string",
        "codigo_vencimento": "string",
        "nome_segmento": "string",
        "quantidade_contratos_em_aberto": "int32",
        "quantidade_variacao_contratos_em_aberto": "int32",
        "codigo_distribuicao": "string",
        "quantidade_coberta": "int64",
        "quantidade_posicoes_bloqueadas": "int64",
        "quantidade_descoberta": "int64",
        "quantidade_total_posicoes": "int64",
        "quantidade_tomadores": "int64",
        "quantidade_doadores": "int64",
        "quantidade_atual": "int64",
        "valor_termo": DEC2,
    },
    INDICES: {
        "nome_segmento": "string",
        "codigo_negociacao": "string",
        "nome_ativo": "string",
        "especie_papel": "string",
        "percentual_participacao": "decimal128(12, 6)",
        "percentual_participacao_acumulada": "decimal128(12, 6)",
        "quantidade_teorica": "int64",
        "data_carteira": DATE,
        "redutor": "decimal128(20, 8)",
        "quantidade_teorica_total": "int64",
    },
}

# Uma linha agro com todas as colunas preenchidas (as da fixture real vêm vazias).
_AGRO_CSV = (
    "RptDt;TckrSymb;ISIN;Asst;XprtnCd;SgmtNm;OpnIntrst;VartnOpnIntrst;DstrbtnId;"
    "CvrdQty;TtlBlckdPos;UcvrdQty;TtlPos;BrrwrQty;LndrQty;CurQty;FwdPric\n"
    "2026-10-29;BGIF27;BRBMEFBGI7Y7;BGI;F27;AGRIBUSINESS;6044;-18;007;1;2;3;4;5;6;"
    "7.000.000.000;1.234,56\n"
    "2026-10-29;CCMK27;BRCCMK000000;CCM;;AGRIBUSINESS;80;3;;;;;;;;;\n"
    "2026-10-29;AALR3T;BRAALRTNO008;AALR;;EQUITY FORWARD;6;;;;;;;;;213900;601,9\n"
)


def _cotahist_text(**por_linha: dict[str, str]) -> str:
    """O COTAHIST da fixture com campos trocados (texto cru) nas linhas ``01``."""
    layout = {field["normalized"]: field for field in _layout()}
    linhas = (FIXTURES / "COTAHIST_D02012024.txt").read_text(encoding="latin-1")
    saida: list[str] = []
    n = 0
    for linha in linhas.splitlines():
        if linha[:2] == "01":
            for campo, valor in por_linha.get(str(n), {}).items():
                f = layout[campo]
                assert len(valor) == f["length"], campo
                linha = linha[: f["start"] - 1] + valor + linha[f["end"] :]
            assert len(linha) == LINE_LENGTH
            n += 1
        saida.append(linha)
    return "\n".join(saida) + "\n"


def _stage(
    tmp_path: Path, dataset_id: str, *, text: str | None = None
) -> tuple[Path, Path]:
    raw, lake = tmp_path / "raw", tmp_path / "lake"
    if dataset_id == COTAHIST:
        target = raw / COTAHIST / "2024" / "cotacaohistorica_2024@20241021.txt"
        target.parent.mkdir(parents=True)
        target.write_text(text or _cotahist_text(), encoding="latin-1")
    elif dataset_id == AGRO:
        target = raw / AGRO / "2026" / "derivativos_agro-2026-10-29.csv"
        target.parent.mkdir(parents=True)
        target.write_text(text or _AGRO_CSV, encoding="utf-8")
    else:
        target = raw / INDICES / "2026" / "indices_carteiras-IBOV-2026-11-03.json"
        target.parent.mkdir(parents=True)
        if text is None:
            shutil.copy(FIXTURES / "indices_carteiras_IBOV_response.json", target)
        else:
            target.write_text(text, encoding="utf-8")
    return raw, lake


def _convert(tmp_path: Path, dataset_id: str, *, text: str | None = None):
    raw, lake = _stage(tmp_path, dataset_id, text=text)
    return converter.convert(raw, lake, datasets=[dataset_id]), lake


def _parquets(lake: Path, dataset_id: str) -> list[Path]:
    return sorted((lake / SOURCE_ID / dataset_id).rglob("*.parquet"))


# --- contracts packaged with the fetcher ----------------------------------------------


def test_schemas_cover_every_dataset() -> None:
    assert set(SCHEMAS) == set(DATASET_SPECS)


@pytest.mark.parametrize("dataset_id", list(DATASET_SPECS))
def test_contract_is_packaged_and_found_by_importlib_resources(
    dataset_id: str,
) -> None:
    resource = (
        resources.files("b3_fetcher") / "contratos" / f"{dataset_id}.columns.toml"
    )
    assert resource.is_file()

    contract = contrato(dataset_id)

    assert isinstance(contract, DataContract)
    assert contract.dataset_id == dataset_id
    assert contract.version == CONTRACT_VERSION[dataset_id]
    assert contract.conformado
    assert contract.colunas_extras == "erro"
    assert contrato(dataset_id) is contract  # cached


def test_every_packaged_contract_belongs_to_a_dataset() -> None:
    folder = resources.files("b3_fetcher") / "contratos"
    names = {
        item.name.removesuffix(".columns.toml")
        for item in folder.iterdir()
        if item.name.endswith(".columns.toml")
    }
    assert names == set(DATASET_SPECS)


def test_missing_contract_is_an_error() -> None:
    with pytest.raises(FileNotFoundError, match="nao-existe"):
        contrato("nao-existe")


@pytest.mark.parametrize("dataset_id", list(DATASET_SPECS))
def test_contract_definition_names_and_descriptions(dataset_id: str) -> None:
    contract = contrato(dataset_id)

    contract.check_definition()
    assert [f.name for f in contract.fields] == list(SCHEMAS[dataset_id])
    for f in contract.fields:
        assert f.description, f"{dataset_id}.{f.name} sem descricao"
        assert f.nome_na_fonte, f"{dataset_id}.{f.name} sem nome_na_fonte"
        assert nome_conforma(f.name), f"{dataset_id}.{f.name} fora do padrão"
        assert f.description.rstrip().endswith("."), f"{dataset_id}.{f.name}"


@pytest.mark.parametrize("dataset_id", list(DATASET_SPECS))
def test_contract_survives_a_toml_round_trip(dataset_id: str) -> None:
    contract = contrato(dataset_id)

    again = DataContract.from_toml(contract.to_toml())

    assert again.sha256() == contract.sha256()
    assert [f.name for f in again.fields] == [f.name for f in contract.fields]


# --- one conversion per dataset -------------------------------------------------------


@pytest.mark.parametrize("dataset_id", list(DATASET_SPECS))
def test_dataset_is_converted_with_names_and_types_of_the_contract(
    dataset_id: str, tmp_path: Path
) -> None:
    result, lake = _convert(tmp_path, dataset_id)

    assert (result.converted, result.skipped, result.errors) == (1, 0, [])
    parquets = _parquets(lake, dataset_id)
    assert parquets
    for parquet in parquets:
        schema = pq.read_schema(parquet)
        assert {f.name: str(f.type) for f in schema} == SCHEMAS[dataset_id]
        # Ordem das colunas = ordem do contrato.
        assert schema.names == [f.name for f in contrato(dataset_id).fields]
        for f in schema:
            assert not pa.types.is_large_string(f.type), f.name
            assert not pa.types.is_null(f.type), f.name
            assert not pa.types.is_dictionary(f.type), f.name
            expected = tipos_logicos_esperados(f.name)
            if expected is not None:
                assert tipo_logico_de_arrow(str(f.type)) in expected, f.name
    assert check_dataset(lake / SOURCE_ID / dataset_id) == []


@pytest.mark.parametrize("dataset_id", list(DATASET_SPECS))
def test_footer_records_schema_contract_and_converter(
    dataset_id: str, tmp_path: Path
) -> None:
    _, lake = _convert(tmp_path, dataset_id)

    for parquet in _parquets(lake, dataset_id):
        meta = {
            k.decode(): v.decode()
            for k, v in (pq.read_schema(parquet).metadata or {}).items()
        }
        assert meta["quantilica.schema_version"] == "2"
        assert meta["quantilica.contract.version"] == str(CONTRACT_VERSION[dataset_id])
        assert meta["quantilica.contract.id"] == dataset_id
        assert meta["quantilica.source_id"] == SOURCE_ID
        assert meta["quantilica.dataset_id"] == dataset_id
        assert meta["quantilica.contract.sha256"] == contrato(dataset_id).sha256()
        assert "b3-fetcher" in meta["quantilica.converter"]
        assert "quantilica.cast_nulls" not in meta or not json.loads(
            meta["quantilica.cast_nulls"]
        )
    descriptor = json.loads(
        (lake / SOURCE_ID / dataset_id / "_dataset.json").read_text()
    )
    assert descriptor["schema_version"] == 2
    assert descriptor["contract_version"] == CONTRACT_VERSION[dataset_id]


# --- values ---------------------------------------------------------------------------


def test_cotahist_values_codes_and_blank_term(tmp_path: Path) -> None:
    text = _cotahist_text(
        **{
            "0": {"prazo": "030", "tipo_mercado_id": "030"},
            "1": {"prazo": "000", "indice_correcao_id": "8"},
        }
    )
    result, lake = _convert(tmp_path, COTAHIST, text=text)

    assert result.errors == []
    [parquet] = _parquets(lake, COTAHIST)
    rows = pq.read_table(parquet).to_pylist()
    assert len(rows) == 6
    first, second, third = rows[0], rows[1], rows[2]
    assert first["data_pregao"] == date(2024, 1, 2)
    assert first["codigo_bdi"] == "02"  # zero à esquerda preservado
    assert first["codigo_negociacao"] == "AALR3"
    assert first["codigo_tipo_mercado"] == "030"  # as três posições do arquivo
    assert first["prazo_termo"] == "030"
    assert first["codigo_tipo_registro"] == "1"
    assert first["valor_abertura"] == Decimal("10.20")
    assert first["valor_maximo"] == Decimal("10.36")
    assert first["valor_ultimo_negocio"] == Decimal("8.50")
    assert first["data_vencimento"] == date(9999, 12, 31)
    assert first["codigo_isin"].startswith("BRAALR")
    assert second["prazo_termo"] == "000"  # prazo zero informado, não vazio
    assert second["codigo_indice_correcao"] == "8"
    assert third["prazo_termo"] is None  # campo em branco


def test_cotahist_bad_numeric_field_fails_the_file(tmp_path: Path) -> None:
    text = _cotahist_text(**{"0": {"preco_abertura": "00000000037X0"}})

    result, lake = _convert(tmp_path, COTAHIST, text=text)

    assert result.converted == 0
    [error] = result.errors
    assert "cotacaohistorica_2024@20241021.txt" in error
    assert not _parquets(lake, COTAHIST)


def test_cotahist_bad_date_fails_the_file(tmp_path: Path) -> None:
    text = _cotahist_text(**{"2": {"data_vencimento": "20241332"}})

    result, lake = _convert(tmp_path, COTAHIST, text=text)

    assert result.converted == 0
    assert len(result.errors) == 1
    assert not _parquets(lake, COTAHIST)


def test_cotahist_binary_bytes_in_the_term_field_are_kept_as_text(
    tmp_path: Path,
) -> None:
    # Em 1986-1991 a fonte traz bytes binários em PRAZOT; a coluna é texto para não
    # perdê-los.
    text = _cotahist_text(**{"0": {"prazo": "\x00\x0f "}})

    result, lake = _convert(tmp_path, COTAHIST, text=text)

    assert result.errors == []
    [parquet] = _parquets(lake, COTAHIST)
    assert pq.read_table(parquet).column("prazo_termo")[0].as_py() == "\x00\x0f"


def test_derivativos_values(tmp_path: Path) -> None:
    result, lake = _convert(tmp_path, AGRO)

    assert (result.converted, result.errors) == (1, [])
    parquets = _parquets(lake, AGRO)
    assert {p.parent.name for p in parquets} == {"contrato=BGI", "contrato=CCM"}
    [bgi] = [p for p in parquets if p.parent.name == "contrato=BGI"]
    row = pq.read_table(bgi).to_pylist()[0]
    assert row["data_posicao"] == date(2026, 10, 29)
    assert row["codigo_negociacao"] == "BGIF27"
    assert row["codigo_distribuicao"] == "007"  # identificador: zeros preservados
    assert row["codigo_ativo_objeto"] == "BGI"
    assert row["quantidade_contratos_em_aberto"] == 6044  # ponto de milhar
    assert row["quantidade_variacao_contratos_em_aberto"] == -18
    assert row["quantidade_atual"] == 7_000_000_000  # não cabe em int32
    assert row["valor_termo"] == Decimal("1234.56")
    [ccm] = [p for p in parquets if p.parent.name == "contrato=CCM"]
    row = pq.read_table(ccm).to_pylist()[0]
    assert row["codigo_vencimento"] is None
    assert row["valor_termo"] is None
    assert row["quantidade_atual"] is None


def test_derivativos_new_source_column_fails_with_a_useful_message(
    tmp_path: Path,
) -> None:
    csv = _AGRO_CSV.replace("FwdPric\n", "FwdPric;NovaColuna\n")
    csv = "\n".join(
        line + ";x" if i else line for i, line in enumerate(csv.splitlines())
    )

    result, lake = _convert(tmp_path, AGRO, text=csv.replace(";x\n", "\n") + "\n")

    assert result.converted == 0
    [error] = result.errors
    assert "derivativos_agro-2026-10-29.csv" in error
    assert "NovaColuna" in error
    assert not _parquets(lake, AGRO)


def test_derivativos_invalid_number_fails_the_file(tmp_path: Path) -> None:
    csv = _AGRO_CSV.replace("6044;-18", "6044;abc")

    result, lake = _convert(tmp_path, AGRO, text=csv)

    # Duas das três linhas filtradas seriam boas, mas uma das duas agro não converte:
    # acima de 0,1% das linhas do contrato BGI.
    assert result.converted == 0
    assert "quantidade_variacao_contratos_em_aberto" in result.errors[0]
    assert not _parquets(lake, AGRO)


def test_indices_values(tmp_path: Path) -> None:
    result, lake = _convert(tmp_path, INDICES)

    assert (result.converted, result.errors) == (1, [])
    [parquet] = _parquets(lake, INDICES)
    rows = pq.read_table(parquet).to_pylist()
    assert len(rows) == 12
    first, second = rows[0], rows[1]
    assert first["codigo_negociacao"] == "ALOS3"
    assert first["percentual_participacao"] == Decimal("0.479")
    assert first["percentual_participacao_acumulada"] is None
    assert second["quantidade_teorica"] == 4_043_349_180
    assert first["especie_papel"] == "ON  ED  NM"
    assert first["data_carteira"] == date(2026, 11, 3)
    assert first["redutor"] == Decimal("13998953.64015646")
    assert first["quantidade_teorica_total"] == 93_803_750_400


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("03/11/26", date(2026, 11, 3)),
        ("1/2/49", date(2049, 2, 1)),  # pivo_ano = 50: 00 a 49 valem 20aa
        ("31/12/50", date(1950, 12, 31)),  # 50 a 99 valem 19aa
        ("03/11/2026", date(2026, 11, 3)),  # ano de quatro dígitos: formato dmy
    ],
)
def test_indices_data_da_carteira_com_ano_de_dois_digitos(
    tmp_path: Path, texto: str, esperado: date
) -> None:
    payload = json.loads(
        (FIXTURES / "indices_carteiras_IBOV_response.json").read_text()
    )
    payload["header"]["date"] = texto

    result, lake = _convert(tmp_path, INDICES, text=json.dumps(payload))

    assert (result.converted, result.errors) == (1, [])
    [parquet] = _parquets(lake, INDICES)
    rows = pq.read_table(parquet).to_pylist()
    assert {r["data_carteira"] for r in rows} == {esperado}
    footer = pq.read_metadata(parquet).metadata
    assert json.loads(footer.get(b"quantilica.cast_nulls", b"{}")) == {}


@pytest.mark.parametrize("texto", ["31/02/26", "2026-11-03", "03/11/26 10:00"])
def test_indices_data_da_carteira_invalida_derruba_o_arquivo(
    tmp_path: Path, texto: str
) -> None:
    payload = json.loads(
        (FIXTURES / "indices_carteiras_IBOV_response.json").read_text()
    )
    payload["header"]["date"] = texto

    result, lake = _convert(tmp_path, INDICES, text=json.dumps(payload))

    assert result.converted == 0
    assert "data_carteira" in result.errors[0]
    assert not _parquets(lake, INDICES)


def test_indices_new_source_column_fails_with_a_useful_message(
    tmp_path: Path,
) -> None:
    payload = json.loads(
        (FIXTURES / "indices_carteiras_IBOV_response.json").read_text()
    )
    payload["results"][0]["novoCampo"] = "x"

    result, _ = _convert(tmp_path, INDICES, text=json.dumps(payload))

    # ``read_indice`` só lê as chaves conhecidas de ``results``: a chave nova não entra
    # no quadro, então a carteira converte (o conversor nunca viu o campo).
    assert result.errors == []


# --- reconversion ---------------------------------------------------------------------


@pytest.mark.parametrize("dataset_id", list(DATASET_SPECS))
def test_second_run_skips_and_edited_contract_reconverts(
    dataset_id: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    raw, lake = _stage(tmp_path, dataset_id)
    assert converter.convert(raw, lake, datasets=[dataset_id]).converted == 1

    again = converter.convert(raw, lake, datasets=[dataset_id])
    assert (again.converted, again.skipped) == (0, 1)

    # Contrato editado (outra versão): a conversão anterior deixa de valer.
    version = CONTRACT_VERSION[dataset_id]
    edited = DataContract.from_toml(
        contrato(dataset_id)
        .to_toml()
        .replace(f"contract_version = {version}", f"contract_version = {version + 1}")
    )
    monkeypatch.setattr("b3_fetcher.lake.contrato", lambda _id: edited)
    redone = converter.convert(raw, lake, datasets=[dataset_id])
    assert (redone.converted, redone.skipped, redone.errors) == (1, 0, [])
