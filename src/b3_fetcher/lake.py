"""Convert raw B3 COTAHIST archives into the Hive-partitioned lake.

Each raw annual ZIP/TXT lands in
``<lake>/b3/cotacaohistorica/ano=<ano>/<file_key>.parquet``.
Quotation records (01) are parsed, typed with exact decimals, dates and integers,
and stored in Parquet format.

The Parquet is typed (``quantilica.schema_version`` 2). Each dataset has a column
contract, packaged as ``contratos/<dataset_id>.columns.toml`` and read by
:func:`contrato`: it names the lake columns, matches them to the names of the source
(the COTAHIST layout fields, the CSV header, the JSON keys) and says how each one is
typed. A column of the source that the contract does not declare is an error; so is a
value that does not parse, beyond the contract's tolerance (the COTAHIST fixed-width
fields are also parsed strictly by :mod:`b3_fetcher.reader`, where any failure stops
the conversion of the file).
"""

from __future__ import annotations

import calendar
import datetime as dt
import json
import logging
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from functools import cache
from importlib import resources
from pathlib import Path
from typing import Any

try:
    import polars as pl
    from quantilica.analytics.lake import LakeWriter, output_id
    from quantilica.analytics.reader import read_csv_resilient
    from quantilica.analytics.schema import DataContract
    from quantilica.core.lake import (
        SCHEMA_VERSION,
        DatasetDescriptor,
        file_key,
        partition_types_for,
        select_current,
    )
except ImportError as exc:
    raise ImportError(
        "b3_fetcher.lake requer o extra 'analysis': "
        "uv add 'b3-fetcher[analysis]' "
        "--index https://index.quantilica.com/simple/"
    ) from exc

from b3_fetcher import __version__
from b3_fetcher.constants import (
    DATASET_ID,
    DERIVATIVOS_AGRO_ID,
    INDICES,
    INDICES_CARTEIRAS_ID,
)
from b3_fetcher.reader import read_records
from b3_fetcher.renomeacoes import renomear

logger = logging.getLogger(__name__)

SOURCE_ID = "b3"
CONTRACTS_PACKAGE = "b3_fetcher"
CONTRACTS_DIR = "contratos"
CONTRACT_SUFFIX = ".columns.toml"
PARTITION_KEYS = ["ano"]
PARTITION_TYPES = partition_types_for(PARTITION_KEYS)

DATASET_SPECS = {
    DATASET_ID: {
        "alias": "cotahist",
        "partition_keys": ["ano"],
        "partition_types": partition_types_for(["ano"]),
    },
    DERIVATIVOS_AGRO_ID: {
        "alias": "derivativos_agro",
        "partition_keys": ["ano", "mes", "dia", "contrato"],
        "partition_types": partition_types_for(["ano", "mes", "dia", "contrato"]),
    },
    INDICES_CARTEIRAS_ID: {
        "alias": "indices_carteiras",
        "partition_keys": ["indice", "ano", "mes", "dia"],
        "partition_types": partition_types_for(["indice", "ano", "mes", "dia"]),
    },
}


@cache
def contrato(dataset_id: str) -> DataContract:
    """Return the packaged column contract of ``dataset_id`` (cached).

    The contract is ``contratos/<dataset_id>.columns.toml`` inside the package,
    read through :mod:`importlib.resources` so it also works from a wheel.

    Raises:
        FileNotFoundError: The dataset has no packaged contract.
        ContratoInvalido: The contract breaks the rules of a typed contract.
    """
    resource = (
        resources.files(CONTRACTS_PACKAGE)
        / CONTRACTS_DIR
        / f"{dataset_id}{CONTRACT_SUFFIX}"
    )
    if not resource.is_file():
        raise FileNotFoundError(
            f"sem contrato de colunas empacotado para {dataset_id!r}"
        )
    return DataContract.from_toml(resource.read_text(encoding="utf-8"))


DATASET_ALIASES = {"cotahist": DATASET_ID}

AGRO_SEGMENT = "AGRIBUSINESS"

_ANNUAL = re.compile(r"_A(?P<year>\d{4})", re.IGNORECASE)
_DAILY = re.compile(r"_D\d{4}(?P<year>\d{4})", re.IGNORECASE)
_YEAR = re.compile(r"(?:^|[-_@])(?P<year>(?:19|20)\d{2})(?:[-_@.]|$)")
#: ``indices-carteiras_2026-11-04_ibrx100@20261104.json``: o índice é o ``slug`` que
#: vem depois da data; a partição ``indice=`` guarda a sigla do dado (``IBRX100``).
_INDICE = re.compile(
    r"indices-carteiras_\d{4}-\d{2}-\d{2}_(?P<indice>[a-z0-9]+)(?=@|\.)",
    re.IGNORECASE,
)
_YMD = re.compile(
    r"(?:^|[-_@])(?P<ano>(?:19|20)\d{2})[-_]?(?P<mes>0[1-9]|1[0-2])[-_]?(?P<dia>0[1-9]|[12]\d|3[01])(?:[-_@.]|$)"
)


@dataclass
class ConvertResult:
    """Counts of a conversion run; ``errors`` holds one message per failure."""

    converted: int = 0
    skipped: int = 0
    errors: list[str] = field(default_factory=list)


def year_from_path(path: Path) -> str | None:
    """Extract 4-digit year from COTAHIST filename."""
    name = path.name
    m_ann = _ANNUAL.search(name)
    if m_ann:
        return m_ann["year"]
    m_day = _DAILY.search(name)
    if m_day:
        return m_day["year"]
    m_yr = _YEAR.search(name)
    if m_yr:
        return m_yr["year"]
    return None


#: Pastas do bruto com os COTAHIST diários e mensais de uma coleta antiga (2014 a
#: abril de 2023). Cada registro deles está no arquivo anual do mesmo ano, que é o
#: que o conversor lê: convertê-los também duplicaria as linhas do ``ano=``.
SUPERADOS_PELO_ANUAL = ("cotacaohistorica-diario", "cotacaohistorica-mensal")

#: ``cotacaohistorica-diario_2022-01-03`` (diário) ou
#: ``cotacaohistorica-mensal_2022-01`` (mensal).
_PERIODO_ARQUIVO = re.compile(
    r"_(?P<data>(?:19|20)\d{2}-(?:0[1-9]|1[0-2])(?:-\d{2})?)(?=@|\.)"
)
_CARIMBO = re.compile(r"@(?P<dia>\d{8})")
#: fim de semana e feriado entre o último pregão e o fim do mês (o anual de 2015
#: tem carimbo 20151230; o mensal 201512, 20151231)
_FOLGA_MENSAL = dt.timedelta(days=4)

# --- Nomes anteriores à convenção do identificador --------------------------------
# REMOVER este bloco inteiro (``_PASTAS_LEGADAS``, ``_INDICE_LEGADO``,
# ``_PERIODO_LEGADO``, ``superado_por_nome_novo``, os usos deles em
# ``superado_pelo_anual``, ``resolve_b3_dataset``, ``resolve_b3_partitions``,
# ``convert`` e ``inventory``) e o teste ``tests/test_lake_nomes_legados.py`` quando o
# bruto de toda instalação estiver renomeado pela regra de ``renomeacoes``. Até lá o
# conversor lê o bruto ainda não renomeado, com o dataset e a partição do nome novo
# (assim a conversão no meio da troca nem quebra nem grava o dataset antigo), e deixa
# de lado o arquivo antigo cujo equivalente já existe com o nome novo (senão os dois
# virariam Parquets distintos na mesma partição e duplicariam as linhas).

#: Pasta anterior à convenção -> id do dataset.
_PASTAS_LEGADAS = {
    "derivativos_agro": DERIVATIVOS_AGRO_ID,
    "indices_carteiras": INDICES_CARTEIRAS_ID,
}
_PASTAS_NOVAS = frozenset(_PASTAS_LEGADAS.values())
#: ``indices_carteiras-IBOV-2026-11-04.json``.
_INDICE_LEGADO = re.compile(
    r"indices_carteiras-(?P<indice>[A-Za-z0-9]+)-", re.IGNORECASE
)
#: ``cotacaohistorica_20220103`` (diário) ou ``cotacaohistorica_202201`` (mensal).
_PERIODO_LEGADO = re.compile(
    r"_(?P<data>(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:\d{2})?)(?=@|\.)"
)


def _identidade_diaria(relative: Path) -> tuple[str, str, str] | None:
    """(pasta, ano, chave) do arquivo diário, já no nome novo; ``None`` se não casa.

    Um arquivo no nome antigo é levado ao nome novo pela regra de renomeação, de modo
    que o antigo e o novo do mesmo dia e índice têm a mesma identidade.
    """
    partes = relative.parts
    if len(partes) < 3:
        return None
    pasta, ano, nome = partes[-3:]
    if pasta in _PASTAS_NOVAS:
        return pasta, ano, file_key(nome)
    if pasta not in _PASTAS_LEGADAS:
        return None
    try:
        novo = renomear("/".join((SOURCE_ID, pasta, ano, nome)))
    except ValueError:
        return None
    if novo is None:
        return None
    _, nova_pasta, ano, nome_novo = novo.split("/")
    return nova_pasta, ano, file_key(nome_novo)


def nomes_novos_presentes(arquivos: Iterable[Path]) -> set[tuple[str, str, str]]:
    """Identidades dos arquivos diários que já têm o nome novo."""
    presentes: set[tuple[str, str, str]] = set()
    for path in arquivos:
        if len(path.parts) >= 3 and path.parts[-3] in _PASTAS_NOVAS:
            ident = _identidade_diaria(path)
            if ident is not None:
                presentes.add(ident)
    return presentes


def superado_por_nome_novo(
    relative: Path, presentes: set[tuple[str, str, str]]
) -> bool:
    """Se o arquivo no nome antigo tem o equivalente no nome novo no bruto."""
    if len(relative.parts) < 3 or relative.parts[-3] not in _PASTAS_LEGADAS:
        return False
    return _identidade_diaria(relative) in presentes


def anuais_vigentes(arquivos: Iterable[Path]) -> dict[str, str]:
    """Ano -> carimbo (AAAAMMDD) da versão mais nova do COTAHIST anual no bruto.

    Só entram os anuais (``cotacaohistorica``); sem carimbo no nome vale o fim dos
    tempos (``99999999``: o anual existe e não se sabe até quando cobre). Quem
    chama passa só as versões vigentes (``versoes_vigentes``): ``select_current``
    trata o sem carimbo como o mais antigo, e o ``convert`` e o ``inventory`` têm
    de concordar com a versão que de fato vira Parquet.
    """
    anuais: dict[str, str] = {}
    for path in arquivos:
        if any(p.lower() in SUPERADOS_PELO_ANUAL for p in path.parent.parts):
            continue
        try:
            if resolve_b3_dataset(path) != DATASET_ID:
                continue
        except B3PathError:
            continue
        ano = year_from_path(path)
        if not ano:
            continue
        m = _CARIMBO.search(path.name)
        anuais[ano] = max(anuais.get(ano, ""), m["dia"] if m else "99999999")
    return anuais


def superado_pelo_anual(path: Path, anuais: Mapping[str, str]) -> bool:
    """Se o arquivo é um COTAHIST diário/mensal contido no anual do mesmo ano.

    Só vale com o anual daquele ano no bruto, de carimbo igual ou posterior ao dia
    (no mensal, ao último dia do mês menos ``_FOLGA_MENSAL``: o último pregão pode
    cair antes do fim do mês, e o carimbo do anual é o do último pregão que ele
    traz). Sem o anual, o diário ou mensal é a única cópia dos dados e não é
    superado.
    """
    if not any(p.lower() in SUPERADOS_PELO_ANUAL for p in path.parent.parts):
        return False
    m = _PERIODO_ARQUIVO.search(path.name) or _PERIODO_LEGADO.search(path.name)
    if not m:
        return False
    data = m["data"].replace("-", "")
    ano = data[:4]
    if len(data) == 6:
        fim = dt.date(int(ano), int(data[4:6]), 1)
        fim = fim.replace(day=calendar.monthrange(fim.year, fim.month)[1])
        data = (fim - _FOLGA_MENSAL).strftime("%Y%m%d")
    return ano in anuais and anuais[ano] >= data


#: Sufixos que o conversor lê (e que entram na escolha da versão vigente).
_SUFIXOS_TABULARES = {".zip", ".txt", ".csv", ".json"}


def arquivos_do_bruto(input_dir: Path) -> list[Path]:
    """Arquivos do bruto que o conversor lê, em ordem de caminho."""
    return sorted(
        p
        for p in Path(input_dir).rglob("*")
        if p.is_file()
        and p.suffix.lower() in _SUFIXOS_TABULARES
        and not p.name.endswith(".manifest.json")
    )


def versoes_vigentes(arquivos: Iterable[Path], input_dir: Path) -> set[Path]:
    """Os arquivos que são a versão vigente do seu bruto (``select_current``).

    O bruto guarda cada versão carimbada (``x@20261101.zip``, ``x@20261102.zip``) e
    todas viram o mesmo Parquet; só a mais nova vale. As anteriores não são
    convertidas (nem relidas a cada rodada) e o inventário as marca ``superado``.
    """
    input_dir = Path(input_dir)
    vigentes = select_current(Path(p).relative_to(input_dir) for p in arquivos)
    return {input_dir / p for p in vigentes}


class B3PathError(ValueError):
    """Arquivo cru cujo dataset ou partição não se deixa inferir do caminho."""


def resolve_b3_dataset(path: Path) -> str:
    """Resolve o dataset de um arquivo cru pelo diretório do grupo ou pelo nome.

    Raises:
        B3PathError: Quando o caminho não identifica nenhum dataset (nada de
            cair em ``cotacaohistorica`` por omissão).
    """
    names = {path.name.lower(), *(part.lower() for part in path.parent.parts)}
    for ds_id in (DERIVATIVOS_AGRO_ID, INDICES_CARTEIRAS_ID):
        if ds_id in names or any(n.startswith(ds_id + "_") for n in names):
            return ds_id
    for legado, ds_id in _PASTAS_LEGADAS.items():
        if legado in names or any(n.startswith(legado + "-") for n in names):
            return ds_id
    if DATASET_ID in names or "cotahist" in path.name.lower():
        return DATASET_ID
    raise B3PathError(f"não foi possível identificar o dataset de {path.name}")


def resolve_b3_partitions(dataset_id: str, path: Path) -> dict[str, str]:
    """Resolve as partições a partir do nome do arquivo cru.

    O nome carrega a data do dado (``<grupo>_AAAA-MM-DD[_<indice>][@<carimbo>].<ext>``).

    Raises:
        B3PathError: Quando faltam a data ou o índice. Nunca assume 01/01 nem
            a data de hoje.
    """
    if dataset_id == DATASET_ID:
        yr = year_from_path(path)
        return {"ano": yr} if yr else {}

    m_ymd = _YMD.search(path.name)
    if not m_ymd:
        raise B3PathError(
            f"{path.name}: sem data AAAA-MM-DD no nome; partição não inferida"
        )
    date = {"ano": m_ymd["ano"], "mes": m_ymd["mes"], "dia": m_ymd["dia"]}
    try:
        dt.date(int(date["ano"]), int(date["mes"]), int(date["dia"]))
    except ValueError as exc:
        raise B3PathError(f"{path.name}: data inválida ({exc})") from exc

    if dataset_id == INDICES_CARTEIRAS_ID:
        m_idx = _INDICE.search(path.name) or _INDICE_LEGADO.search(path.name)
        if not m_idx or m_idx["indice"].upper() not in INDICES:
            raise B3PathError(f"{path.name}: índice desconhecido ou ausente")
        return {"indice": m_idx["indice"].upper(), **date}
    return date  # contrato é definido por linha, na conversão


_DERIVATIVOS_OBRIGATORIAS = ("RptDt", "TckrSymb", "Asst", "SgmtNm")


def read_derivativos_agro(path: Path) -> dict[str, pl.DataFrame]:
    """Lê o ``DerivativesOpenPosition`` e devolve o segmento agro por contrato.

    Tudo é lido como texto (``infer_schema=False``) e com os nomes do cabeçalho da
    fonte (``RptDt``, ``TckrSymb``...): ticker e ISIN nunca viram número, e a data, os
    inteiros e o decimal com vírgula são convertidos pelo contrato de colunas na
    gravação.

    Returns:
        ``{ativo_objeto: DataFrame}`` (``BGI``, ``CCM``, ``ICF``, ``SJC``, ``ETH``…)
        só com as linhas do segmento ``AGRIBUSINESS``.

    Raises:
        ValueError: Se o arquivo não tiver o cabeçalho esperado (ex.: HTML).
    """
    skip = 0
    with open(path, "rb") as fh:
        first = fh.readline().decode("utf-8", errors="replace")
    if first.lower().startswith("status do arquivo"):
        skip = 1  # "Status do Arquivo: Final" antes do cabeçalho
    df = read_csv_resilient(path, separator=";", infer_schema=False, skip_rows=skip)
    # ``read_csv_resilient`` devolve DataFrame ou LazyFrame; aqui a leitura é
    # sempre eager (``lazy`` fica no padrão ``False``).
    assert isinstance(df, pl.DataFrame)
    missing = set(_DERIVATIVOS_OBRIGATORIAS) - set(df.columns)
    if missing:
        raise ValueError(f"cabeçalho inesperado, faltam {sorted(missing)}")
    df = df.filter(pl.col("SgmtNm") == AGRO_SEGMENT)
    return {
        contrato: part.drop_nulls("Asst")
        for (contrato,), part in df.partition_by(
            "Asst", as_dict=True, include_key=True
        ).items()
        if contrato
    }


def _sem_milhar(texto: str | None) -> str | None:
    """Inteiro com ponto de milhar (``93.828.197.827``) sem os pontos."""
    return None if texto is None else texto.replace(".", "")


def read_indice(path: Path) -> pl.DataFrame:
    """Lê a carteira de um índice (JSON do ``GetPortfolioDay``).

    As colunas levam as chaves da resposta (``segment``, ``cod``, ``asset``,
    ``type``, ``part``, ``partAcum``, ``theoricalQty``) e, para o cabeçalho
    repetido em cada linha, ``header.date`` (texto, ``dd/mm/aa``), ``header.reductor`` e
    ``header.theoricalQty``; os números ficam como texto (os decimais em formato
    brasileiro, as quantidades sem o ponto de milhar) e o contrato de colunas os
    converte na gravação.

    Resposta sem carteira (``header`` e ``results`` nulos: a B3 não tem carteira
    para a data) devolve o quadro vazio, com o mesmo esquema da carteira.

    Raises:
        ValueError: Se o JSON tiver só um de ``header``/``results``, ou nenhum dos
            dois como chaves da resposta.
    """
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    header, results = payload.get("header"), payload.get("results")
    vazia = "header" in payload and "results" in payload and header is None is results
    if vazia:
        header, results = {}, []
    elif not header or not results:
        raise ValueError("JSON sem header/results")
    df = pl.DataFrame(
        results,
        schema={
            "segment": pl.String,
            "cod": pl.String,
            "asset": pl.String,
            "type": pl.String,
            "part": pl.String,
            "partAcum": pl.String,
            "theoricalQty": pl.String,
        },
    )
    # A data do cabeçalho (``dd/mm/aa``) segue como a resposta a escreve: o contrato
    # a lê (formatos ``dmy`` e ``dmy2``, este com o ``pivo_ano`` declarado).
    data_carteira = None if vazia else header["date"]
    return df.with_columns(
        # Quantidades são inteiros com ponto de milhar (``4.043.349.180``): o ponto
        # sai aqui, porque um valor como ``1.234`` seria ambíguo para o contrato.
        pl.col("theoricalQty").str.replace_all(".", "", literal=True),
        pl.lit(data_carteira, dtype=pl.String).alias("header.date"),
        pl.lit(header.get("reductor"), dtype=pl.String).alias("header.reductor"),
        pl.lit(_sem_milhar(header.get("theoricalQty")), dtype=pl.String).alias(
            "header.theoricalQty"
        ),
    )


def _one_line(exc: BaseException, limit: int = 600) -> str:
    """The error message on one line, so a cast failure keeps its column and examples.

    The writer's message for a failed cast lists the columns on the lines after the
    first; keeping only the first would hide which column broke.
    """
    parts = [line.strip() for line in str(exc).splitlines() if line.strip()]
    text = " ".join(parts) if parts else repr(exc)
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _derivativos_em_dia(
    writer: LakeWriter, path: Path, partitions: dict[str, str], versao: int
) -> bool:
    """Se todos os contratos do arquivo de derivativos já estão em dia no lake.

    O contrato (``contrato=``, o último nível da partição) só se conhece lendo
    as linhas do arquivo. A conversão declara ao lake, antes da primeira gravação,
    todas as saídas do arquivo (um contrato cada, ``origin_outputs``); aqui,
    ``LakeWriter.origin_complete`` confirma, só pelos rodapés e pelo sidecar, que
    todas existem com o sha256 atual (e a partição do dia é a do nome). Um arquivo
    gravado sem a declaração, ou cuja conversão parou no meio, não está em dia:
    é lido como antes. O mesmo vale para um Parquet gravado sem o contrato de colunas
    ou com outra ``contract_version``. Também ``False`` com ``force``.
    """
    if writer.force or not writer.origin_complete(path, contract_version=versao):
        return False
    saidas = writer.origin_outputs(path, contract_version=versao)
    prefixo = output_id(partitions, "")
    return bool(saidas) and all(o.startswith(prefixo) for o in saidas)


class LakeConverter:
    """Converter registered under the ``quantilica.lake`` entry point."""

    source_id = SOURCE_ID

    def datasets(self) -> list[str]:
        """Dataset ids this converter writes to the lake."""
        return list(DATASET_SPECS)

    def all_datasets(self) -> list[str]:
        """All dataset ids supported by this converter."""
        return list(DATASET_SPECS)

    def convert(
        self,
        input_dir: Path,
        lake_dir: Path,
        *,
        datasets: list[str] | None = None,
        force: bool = False,
    ) -> ConvertResult:
        """Convert raw B3 files into ``lake_dir``.

        Args:
            input_dir: Root directory containing raw files.
            lake_dir: Root of the lake.
            datasets: Optional list of dataset ids to convert; None converts all.
            force: Reconvert even if sha256 already matches in the lake.

        Returns:
            ConvertResult: Files converted, skipped, and error messages. Arquivos
            cujo dataset/partição não se infere do caminho viram erro contado.
        """
        input_dir = Path(input_dir)
        lake_dir = Path(lake_dir)
        result = ConvertResult()
        if not input_dir.is_dir():
            result.errors.append(f"diretório '{input_dir}' não existe")
            return result

        requested_canonical: set[str] | None = None
        if datasets:
            requested_canonical = set()
            unknown = set()
            for d in datasets:
                canonical = DATASET_ALIASES.get(d, d)
                if canonical in DATASET_SPECS:
                    requested_canonical.add(canonical)
                else:
                    unknown.add(d)
            if unknown:
                for u in sorted(unknown):
                    result.errors.append(f"dataset desconhecido: {u}")
                return result

        files = arquivos_do_bruto(input_dir)
        vigentes = versoes_vigentes(files, input_dir)
        anuais = anuais_vigentes(
            p.relative_to(input_dir) for p in files if p in vigentes
        )

        writers: dict[str, LakeWriter] = {}

        novos = nomes_novos_presentes(p.relative_to(input_dir) for p in files)

        for path in files:
            relative = path.relative_to(input_dir)
            if superado_pelo_anual(relative, anuais):
                continue  # contido no COTAHIST anual; ver SUPERADOS_PELO_ANUAL
            if superado_por_nome_novo(relative, novos):
                continue  # o mesmo dia já está no bruto com o nome novo
            try:
                ds_id = resolve_b3_dataset(path.relative_to(input_dir))
            except B3PathError as exc:
                if requested_canonical is None:
                    result.errors.append(str(exc))
                continue
            if requested_canonical and ds_id not in requested_canonical:
                continue
            if path not in vigentes:
                # Versão anterior do mesmo bruto (``x@AAAAMMDD``): a vigente vira
                # o Parquet; converter as duas faria uma sobrescrever a outra.
                result.skipped += 1
                continue
            try:
                partitions = resolve_b3_partitions(ds_id, path)
            except B3PathError as exc:
                result.errors.append(str(exc))
                continue

            if ds_id == DATASET_ID and "ano" not in partitions:
                result.errors.append(
                    f"{path.name}: não foi possível inferir o ano da partição"
                )
                continue

            spec = DATASET_SPECS[ds_id]
            if ds_id not in writers:
                writers[ds_id] = LakeWriter(
                    lake_dir / SOURCE_ID / ds_id,
                    DatasetDescriptor(
                        source_id=SOURCE_ID,
                        dataset_id=ds_id,
                        alias=spec["alias"],
                        partition_keys=spec["partition_keys"],
                        partition_types=spec["partition_types"],
                        schema_version=SCHEMA_VERSION,
                    ),
                    force=force,
                )
            writer = writers[ds_id]
            converter_tag = f"b3-fetcher {__version__}"
            contract = contrato(ds_id)

            try:
                # Em dia no lake: pula antes de ler o bruto (montagem de rede
                # lenta); a decisao usa so o sidecar e rodapes de Parquet.
                if ds_id == DERIVATIVOS_AGRO_ID:
                    em_dia = _derivativos_em_dia(
                        writer, path, partitions, contract.version
                    )
                else:
                    em_dia = writer.is_current(
                        path, partitions=partitions, contract=contract
                    )
                if em_dia:
                    result.skipped += 1
                    continue
                if ds_id == DATASET_ID:
                    frames = {None: read_records(path, source_names=True)}
                elif ds_id == DERIVATIVOS_AGRO_ID:
                    frames = dict(read_derivativos_agro(path))
                else:
                    frames = {None: read_indice(path)}
                if not frames:
                    result.errors.append(f"{path.name}: sem linhas do segmento agro")
                    continue
                # Todas as saídas do arquivo (um contrato cada), conhecidas antes
                # da primeira gravação e iguais a cada execução para os mesmos
                # bytes: o lake as registra e só dá o arquivo por completo (pulo)
                # quando todas existem.
                destinos: dict[str | None, dict[str, Any]] = {}
                for ativo in frames:
                    parts = dict(partitions)
                    if ativo is not None:
                        parts["contrato"] = ativo
                    destinos[ativo] = parts
                saidas = sorted(output_id(p, file_key(path)) for p in destinos.values())
                statuses = []
                for ativo, df in frames.items():
                    parts = destinos[ativo]
                    written = writer.write_polars(
                        df,
                        path,
                        partitions=parts,
                        contract=contract,
                        converter=converter_tag,
                        origin_outputs=saidas if ds_id == DERIVATIVOS_AGRO_ID else None,
                    )
                    statuses.append(written.status)
            except Exception as exc:  # noqa: BLE001 - erro contado por arquivo
                result.errors.append(f"{path.name}: {_one_line(exc)}")
                continue

            if all(status == "skipped" for status in statuses):
                result.skipped += 1
            else:
                result.converted += 1

        return result

    def inventory(self, input_dir: Path) -> list[Any]:
        """Return planned datasets for each raw file."""
        from quantilica.core.lake import Planned

        input_dir = Path(input_dir)
        if not input_dir.is_dir():
            return []

        planned: list[Planned] = []
        todos = sorted(input_dir.rglob("*"))
        tabulares = arquivos_do_bruto(input_dir)
        vigentes = versoes_vigentes(tabulares, input_dir)
        anuais = anuais_vigentes(
            p.relative_to(input_dir) for p in tabulares if p in vigentes
        )
        novos = nomes_novos_presentes(p.relative_to(input_dir) for p in tabulares)
        for path in todos:
            if not path.is_file() or path.name.endswith((".manifest.json", ".tmp")):
                continue
            if path.suffix.lower() in _SUFIXOS_TABULARES:
                relative = path.relative_to(input_dir)
                if (
                    superado_pelo_anual(relative, anuais)
                    or superado_por_nome_novo(relative, novos)
                    or path not in vigentes
                ):
                    planned.append(Planned(path, skip_reason="superado"))
                    continue
                try:
                    ds_id = resolve_b3_dataset(relative)
                except B3PathError:
                    # Sem dataset e sem motivo para ignorar: o conversor espera um
                    # Parquet (e não o gera), então a auditoria acusa o arquivo.
                    planned.append(Planned(path))
                    continue
                planned.append(Planned(path, dataset=ds_id))
            else:
                planned.append(Planned(path, skip_reason="nao_tabular"))
        return planned


converter = LakeConverter()
