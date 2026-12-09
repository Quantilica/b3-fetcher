"""Regra de renomeação do bruto da B3 (ponto de entrada ``quantilica.renomeacoes``).

A convenção do identificador de dataset troca duas pastas e o prefixo dos
arquivos diários:

- ``derivativos_agro`` -> ``derivativos-agro``;
- ``indices_carteiras`` -> ``indices-carteiras``;
- o nome do arquivo passa a ser ``<pasta>_<data>[_<slug>][@<carimbo>].<ext>``,
  em que o prefixo é a pasta nova, a data é o token de partição diário
  (``AAAA-MM-DD``) e o índice (``IBOV``, ``IBRX100``...) vira o ``slug`` em
  kebab minúsculo;
- as pastas do COTAHIST diário e mensal da coleta antiga (2014 a abril de 2023)
  mantêm o nome da pasta, mas o prefixo do arquivo passa a ser a pasta e o token
  ganha hífens: ``cotacaohistorica-diario/<ano>/cotacaohistorica_AAAAMMDD@<c>.<ext>``
  -> ``cotacaohistorica-diario/<ano>/cotacaohistorica-diario_AAAA-MM-DD@<c>.<ext>``
  e ``cotacaohistorica-mensal/<ano>/cotacaohistorica_AAAAMM@<c>.<ext>`` ->
  ``cotacaohistorica-mensal/<ano>/cotacaohistorica-mensal_AAAA-MM@<c>.<ext>``. O
  formato do diário foi conferido no bruto real; o do mensal **não foi confirmado**
  (não há cópia dele no bruto local nem em fixture do repositório além do formato
  que o ``lake`` já assume, ``cotacaohistorica_AAAAMM``), e a regra o cobre pelo
  formato mais provável: se algum nome real fugir dele, a regra recusa (``ValueError``)
  em vez de adivinhar.

O carimbo ``@AAAAMMDD`` não se inventa na renomeação: arquivos sem carimbo
continuam sem ele, e um carimbo já gravado é mantido. O ``cotacaohistorica`` anual já
está na convenção e não muda, assim como o que já tem o nome novo (a regra é
idempotente). Um caminho desconhecido sob uma pasta legada (nome fora do padrão, ou
profundidade diferente de ``<pasta>/<ano>/<arquivo>``) é erro (``ValueError``):
renomear só a pasta deixaria o arquivo fora da convenção.

A regra devolve só o caminho novo; o ``dataset_id`` é a pasta nova (segundo
segmento), que é o que o protocolo assume.
"""

from __future__ import annotations

import re

from .constants import SOURCE_ID

PASTAS = {
    "derivativos_agro": "derivativos-agro",
    "indices_carteiras": "indices-carteiras",
}
"""Pasta legada -> pasta nova."""

_DATA = r"(?P<data>\d{4}-\d{2}-\d{2})"
_CARIMBO = r"(?P<carimbo>@\d{8}(?:T\d{6})?)?"
_EXT = r"(?P<ext>\.[A-Za-z0-9]+)"
_NOME = {
    "derivativos_agro": re.compile(rf"^derivativos_agro-{_DATA}{_CARIMBO}{_EXT}$"),
    "indices_carteiras": re.compile(
        rf"^indices_carteiras-(?P<indice>[A-Za-z0-9]+)-{_DATA}{_CARIMBO}{_EXT}$"
    ),
}


_ANO = r"(?:19|20)\d{2}"
_MES = r"(?:0[1-9]|1[0-2])"
_DIA = r"(?:0[1-9]|[12]\d|3[01])"
# Pastas do COTAHIST diário e mensal: nome antigo (``cotacaohistorica_<período>``) e
# nome novo (``<pasta>_<período com hífens>``); a pasta não muda.
_COTAHIST = {
    "cotacaohistorica-diario": (
        re.compile(
            rf"^cotacaohistorica_(?P<ano>{_ANO})(?P<mes>{_MES})(?P<dia>{_DIA})"
            rf"{_CARIMBO}{_EXT}$"
        ),
        re.compile(rf"^cotacaohistorica-diario_{_ANO}-{_MES}-{_DIA}{_CARIMBO}{_EXT}$"),
    ),
    "cotacaohistorica-mensal": (
        re.compile(
            rf"^cotacaohistorica_(?P<ano>{_ANO})(?P<mes>{_MES}){_CARIMBO}{_EXT}$"
        ),
        re.compile(rf"^cotacaohistorica-mensal_{_ANO}-{_MES}{_CARIMBO}{_EXT}$"),
    ),
}


def _slug(valor: str) -> str:
    """Sigla do índice em kebab minúsculo (``IBRX100`` -> ``ibrx100``)."""
    return re.sub(r"[^a-z0-9]+", "-", valor.lower()).strip("-")


def renomear(caminho: str) -> str | None:
    """Caminho novo do arquivo do bruto da B3, ou ``None`` se não muda.

    Args:
        caminho: ``original_path`` relativo à raiz do bruto, por exemplo
            ``b3/derivativos_agro/2026/derivativos_agro-2026-11-18.csv``.

    Raises:
        ValueError: O arquivo está numa pasta legada, mas o nome não segue o
            padrão conhecido.
    """
    partes = caminho.split("/")
    if len(partes) < 3 or partes[0] != SOURCE_ID:
        return None
    pasta = partes[1]
    if pasta in _COTAHIST:
        return _renomear_cotahist(partes)
    padrao = _NOME.get(pasta)
    if padrao is None:
        return None
    # Tudo o que está sob uma pasta legada, em qualquer profundidade, ou casa com o
    # padrão (``<pasta>/<ano>/<arquivo>``) ou é erro: renomear só a pasta deixaria o
    # arquivo fora da convenção.
    nome = partes[-1]
    achado = padrao.match(nome) if len(partes) == 4 else None
    if achado is None:
        raise ValueError(
            f"Caminho fora do padrão em {pasta}/: {'/'.join(partes[1:])!r}"
        )
    ano = partes[2]
    nova = PASTAS[pasta]
    slug = _slug(achado["indice"]) if "indice" in achado.groupdict() else ""
    base = "_".join(p for p in (nova, achado["data"], slug) if p)
    novo_nome = f"{base}{achado['carimbo'] or ''}{achado['ext']}"
    return f"{SOURCE_ID}/{nova}/{ano}/{novo_nome}"


def _renomear_cotahist(partes: list[str]) -> str | None:
    """COTAHIST diário e mensal: prefixo = pasta e token com hífens (a pasta fica)."""
    pasta = partes[1]
    antigo, novo = _COTAHIST[pasta]
    nome = partes[-1]
    if len(partes) == 4:
        if novo.match(nome):
            return None  # já na convenção
        achado = antigo.match(nome)
        if achado is not None:
            dia = achado.groupdict().get("dia")
            token = "-".join(p for p in (achado["ano"], achado["mes"], dia) if p)
            return (
                f"{SOURCE_ID}/{pasta}/{partes[2]}/"
                f"{pasta}_{token}{achado['carimbo'] or ''}{achado['ext']}"
            )
    raise ValueError(f"Caminho fora do padrão em {pasta}/: {'/'.join(partes[1:])!r}")
