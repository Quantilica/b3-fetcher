"""Data repository layout for B3 COTAHIST artifacts.

Files are stored as ``cotacaohistorica/<year>/cotacaohistorica_<year>@<stamp>.zip``
so each new remote version (identified by ``Last-Modified``) lands as a distinct
local file.

Os arquivos diários seguem ``<pasta>_<AAAA-MM-DD>[_<índice>]@<AAAAMMDD>.<ext>``, em
que a pasta é o id do dataset (``derivativos-agro``, ``indices-carteiras``), o índice
é a sigla em kebab minúsculo (``ibov``) e o carimbo é a data do dado.
"""

from __future__ import annotations

import datetime as dt
import os
import re
from pathlib import Path
from typing import Any

from quantilica.core.storage import BaseDataRepository, build_stamped_filename

from .constants import DATASET_ID, DERIVATIVOS_AGRO_ID, INDICES_CARTEIRAS_ID


def _slug(value: str) -> str:
    """Sigla do índice em kebab minúsculo (``IBRX100`` -> ``ibrx100``)."""
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


class DataRepository(BaseDataRepository):
    """Repository for B3 COTAHIST archives."""

    def __init__(self, root: str | os.PathLike[str]) -> None:
        """Initialize the data repository.

        Args:
            root: The root directory for the repository.
        """
        super().__init__(root)

    def path_for_entry(
        self,
        entry: dict[str, Any],
        *,
        last_modified: dt.date | None = None,
    ) -> Path:
        """Compute the local path for a COTAHIST dataset entry.

        Args:
            entry: Dataset entry metadata (must carry ``year`` and ``ext``).
            last_modified: Last modified date to stamp, or None.

        Returns:
            The destination path for the entry.
        """
        year = entry["year"]
        ext = entry.get("ext", "zip")
        if entry.get("protocol") in ("requestname", "portfolio"):
            return self.path_for_daily_entry(entry)
        timestamp = last_modified or dt.date.today()
        filename = build_stamped_filename(
            DATASET_ID, year, ext=ext, timestamp=timestamp
        )
        return self.dataset_path(DATASET_ID, str(year), filename)

    def path_for_daily_entry(self, entry: dict[str, Any]) -> Path:
        """Path of a daily file.

        Layout: ``<grupo>/<ano>/<grupo>_<data>[_<indice>]@<data>.<ext>``.

        The data date is part of the name and the file is final, so the path does
        not depend on ``Last-Modified`` (the B3 token endpoint has no ``HEAD``): the
        stamp is the data date itself. A file of the same date already on disk,
        stamped or not, is the path of the entry (no second version of the same
        day).
        """
        group = str(entry["group"])
        date = str(entry["date"])
        year = str(entry["year"])
        ext = str(entry.get("ext", "csv"))
        slug = _slug(str(entry["indice"])) if "indice" in entry else None
        stem = "_".join(p for p in (group, date, slug) if p)
        existente = self._daily_existente(group, year, stem, ext)
        if existente is not None:
            return existente
        legado = self._daily_legado(group, year, date, entry.get("indice"), ext)
        if legado is not None:
            return legado
        filename = build_stamped_filename(
            group, date, slug, ext=ext, timestamp=dt.date.fromisoformat(date)
        )
        return self.dataset_path(group, year, filename)

    def _daily_existente(
        self, group: str, year: str, stem: str, ext: str
    ) -> Path | None:
        """O arquivo do dia já gravado (``<stem>[@<carimbo>].<ext>``), ou ``None``."""
        base = self.dataset_path(group, year)
        if not base.is_dir():
            return None
        candidatos = [
            p
            for p in (*base.glob(f"{stem}.{ext}"), *base.glob(f"{stem}@*.{ext}"))
            if p.is_file()
        ]
        return max(candidatos, default=None, key=lambda p: p.name)

    def daily_dates(self, group: str) -> set[dt.date]:
        """Datas dos arquivos diários já gravados de ``group`` (sem rede).

        Lê só os nomes ``<grupo>_<data>[_<indice>][@<carimbo>].<ext>`` em
        ``<grupo>/<ano>/``. O manifesto lateral (``<nome>.manifest.json``) conta como
        o arquivo: depois do envio o dado sai da pasta e fica só o manifesto.
        Arquivos parciais ficam de fora.
        """
        dates = self._daily_dates_in(self.dataset_path(group), _DAILY_DATE)
        legado = _PASTAS_LEGADAS.get(group)
        if legado is not None:
            dates |= self._daily_dates_in(self.dataset_path(legado), _DAILY_DATE_LEGADO)
        return dates

    @staticmethod
    def _daily_dates_in(base: Path, padrao: re.Pattern[str]) -> set[dt.date]:
        dates: set[dt.date] = set()
        if not base.is_dir():
            return dates
        for path in base.glob("*/*"):
            found = padrao.search(path.name)
            if found is None or not path.is_file():
                continue
            try:
                dates.add(dt.date.fromisoformat(found.group(1)))
            except ValueError:
                continue
        return dates

    # --- Nomes anteriores à convenção do identificador ---------------------------
    # REMOVER (junto com o teste tests/test_lake_nomes_legados.py) quando o bruto de
    # todas as instalações estiver renomeado: enquanto existirem as pastas antigas
    # (``derivativos_agro``, ``indices_carteiras``), a coleta não baixa de novo um dia
    # que elas já têm, e a conferência de dias sem arquivo as conta.

    def _daily_legado(
        self, group: str, year: str, date: str, indice: Any, ext: str
    ) -> Path | None:
        pasta = _PASTAS_LEGADAS.get(group)
        if pasta is None:
            return None
        nome = f"{pasta}-{indice}-{date}.{ext}" if indice else f"{pasta}-{date}.{ext}"
        path = self.dataset_path(pasta, year, nome)
        return path if path.is_file() else None


_DAILY_DATE = re.compile(
    r"_(\d{4}-\d{2}-\d{2})(?:_[a-z0-9-]+)?(?:@\d{8}(?:T\d{6})?)?"
    r"\.[A-Za-z0-9]+(?:\.manifest\.json)?$"
)

# Pasta nova -> pasta anterior à convenção (ver o bloco "Nomes anteriores" acima).
_PASTAS_LEGADAS = {
    DERIVATIVOS_AGRO_ID: "derivativos_agro",
    INDICES_CARTEIRAS_ID: "indices_carteiras",
}
_DAILY_DATE_LEGADO = re.compile(
    r"-(\d{4}-\d{2}-\d{2})\.[A-Za-z0-9]+(?:\.manifest\.json)?$"
)
