"""B3 dataset catalog.

``cotacaohistorica`` (COTAHIST) is published as one ZIP per year, covering 1986 up
to the current year. ``derivativos-agro`` (daily, A4 two-step token) and
``indices-carteiras`` (current index portfolios) complete the catalog.
"""

from __future__ import annotations

import datetime as dt
import os
from typing import Any

from .constants import (
    ANNUAL_PENDING_GRACE_DAYS,
    DATASET_ID,
    DEFAULT_LOOKBACK_BUSINESS_DAYS,
    DERIVATIVOS_AGRO_ID,
    FILE_NAMES,
    INDICES,
    INDICES_CARTEIRAS_ID,
    LOOKBACK_ENV,
    MIN_YEAR,
)
from .fetcher import build_annual_url
from .source import build_requestname_url, index_url

GROUPS = {
    DATASET_ID: {
        "name": "Cotações Históricas da B3 (COTAHIST)",
        "description": (
            "Série histórica de cotações da B3 desde 1986 "
            "(arquivos anuais COTAHIST_A<ano>.zip)."
        ),
    }
}

GROUP_ALIASES: dict[str, list[str]] = {}

EXPANDED_GROUPS = {
    DERIVATIVOS_AGRO_ID: {
        "name": "Derivativos Agropecuários",
        "description": (
            "Posições em aberto em derivativos (DerivativesOpenPosition), "
            "segmento AGRIBUSINESS: BGI, CCM, ICF, SJC e demais."
        ),
    },
    INDICES_CARTEIRAS_ID: {
        "name": "Composição de Carteiras de Índices",
        "description": (
            "Composição e pesos teóricos vigentes dos índices da B3 "
            "(IBOV, IBRX100, SMLL, IDIV, IFIX, IFIL)."
        ),
    },
}

# ``btc_posicoes_abertas`` (empréstimo de ativos) não está aqui de propósito: a
# sondagem de 2026-11-03 não achou ``fileName`` do ``requestname`` nem tabela para
# ele. Sem fonte, sem dataset.

EXPANDED_GROUP_ALIASES: dict[str, list[str]] = {}

ALL_GROUPS = {**GROUPS, **EXPANDED_GROUPS}
ALL_GROUP_ALIASES = {**GROUP_ALIASES, **EXPANDED_GROUP_ALIASES}


def business_days(end: dt.date, count: int) -> list[dt.date]:
    """Os ``count`` dias úteis (seg-sex) terminando em ``end``, em ordem crescente.

    Feriados não são conhecidos aqui: a B3 responde 400 para eles e o ``sync``
    os ignora sem erro.
    """
    days: list[dt.date] = []
    day = end
    while len(days) < count:
        if day.weekday() < 5:
            days.append(day)
        day -= dt.timedelta(days=1)
    return sorted(days)


def _lookback() -> int:
    raw = os.environ.get(LOOKBACK_ENV, "").strip()
    try:
        value = int(raw) if raw else DEFAULT_LOOKBACK_BUSINESS_DAYS
    except ValueError:
        value = DEFAULT_LOOKBACK_BUSINESS_DAYS
    return max(1, value)


def _annual_entries(today: dt.date) -> list[dict[str, Any]]:
    """COTAHIST anual de ``MIN_YEAR`` ao ano de ``today``.

    O do ano corrente leva ``pending_publication`` nos primeiros
    ``ANNUAL_PENDING_GRACE_DAYS`` dias do ano, antes do primeiro pregão publicado.
    """
    pending_until = dt.date(today.year, 1, 1) + dt.timedelta(
        days=ANNUAL_PENDING_GRACE_DAYS
    )
    entries: list[dict[str, Any]] = []
    for year in range(MIN_YEAR, today.year + 1):
        entry: dict[str, Any] = {
            "id": f"{DATASET_ID}-{year}",
            "group": DATASET_ID,
            "year": year,
            "url": build_annual_url(year),
            "ext": "zip",
        }
        if year == today.year and today <= pending_until:
            entry["pending_publication"] = True
        entries.append(entry)
    return entries


def list_datasets(
    group: str | None = None, *, today: dt.date | None = None
) -> list[dict[str, Any]]:
    """List the available B3 dataset partitions.

    Args:
        group: Group name or alias (``cotacaohistorica``, ``derivativos-agro``,
            ``indices-carteiras``). ``None`` lists ``cotacaohistorica``.
        today: Reference date (tests); defaults to today.

    Returns:
        Entries for the requested group. ``derivativos-agro`` lists one entry per
        business day of the lookback window (``B3_LOOKBACK_DAYS``, default 5);
        ``indices-carteiras`` lists one entry per index (the endpoint only serves
        the current portfolio).

    Raises:
        ValueError: If an unknown group is requested.
    """
    if group is not None:
        canonical_group = EXPANDED_GROUP_ALIASES.get(group, [group])[0]
        if canonical_group not in ALL_GROUPS:
            raise ValueError(f"Grupo desconhecido: {group!r}")
    else:
        canonical_group = DATASET_ID

    today = today or dt.date.today()

    if canonical_group == DATASET_ID:
        return _annual_entries(today)

    if canonical_group == DERIVATIVOS_AGRO_ID:
        return [
            {
                "id": f"{DERIVATIVOS_AGRO_ID}_{day.isoformat()}",
                "group": DERIVATIVOS_AGRO_ID,
                "dataset_id": DERIVATIVOS_AGRO_ID,
                "date": day.isoformat(),
                "year": day.year,
                "file_name": FILE_NAMES[DERIVATIVOS_AGRO_ID],
                "url": build_requestname_url(FILE_NAMES[DERIVATIVOS_AGRO_ID], day),
                "protocol": "requestname",
                "ext": "csv",
            }
            for day in business_days(today, _lookback())
        ]

    # indices-carteiras
    return [
        {
            "id": f"{INDICES_CARTEIRAS_ID}_{today.isoformat()}_{indice.lower()}",
            "group": INDICES_CARTEIRAS_ID,
            "dataset_id": INDICES_CARTEIRAS_ID,
            "indice": indice,
            "date": today.isoformat(),
            "year": today.year,
            "url": index_url(indice),
            "protocol": "portfolio",
            "ext": "json",
        }
        for indice in INDICES
    ]
