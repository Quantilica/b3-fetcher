"""Redistribuição restrita declarada no ``FetcherInfo`` (a identidade está no kit)."""

from __future__ import annotations

from b3_fetcher.plugin import fetcher


def test_redistribuicao_restrita():
    from quantilica.core.registry import is_redistributable

    assert fetcher.info.redistribuicao == "restrita"
    assert fetcher.info.restricao_nota
    assert is_redistributable(fetcher.info) is False
