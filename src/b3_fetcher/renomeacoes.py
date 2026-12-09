"""Regra de renomeação do bruto da B3 (ponto de entrada ``quantilica.renomeacoes``).

A convenção do identificador de dataset troca duas pastas e o prefixo dos
arquivos diários:

- ``derivativos_agro`` -> ``derivativos-agro``;
- ``indices_carteiras`` -> ``indices-carteiras``;
- o nome do arquivo passa a ser ``<pasta>_<data>[_<slug>][@<carimbo>].<ext>``,
  em que o prefixo é a pasta nova, a data é o token de partição diário
  (``AAAA-MM-DD``) e o índice (``IBOV``, ``IBRX100``...) vira o ``slug`` em
  kebab minúsculo.

O carimbo ``@AAAAMMDD`` não se inventa na renomeação: arquivos sem carimbo
continuam sem ele, e um carimbo já gravado é mantido. ``cotacaohistorica`` já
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
