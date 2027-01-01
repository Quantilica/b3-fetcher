"""API obsoleta: avisa quando usada, não quando importada."""

from __future__ import annotations

import subprocess
import sys
import warnings

import pytest

pytest.importorskip("polars")
pytest.importorskip("quantilica.analytics.lake")

from b3_fetcher.lake import LakeConverter  # noqa: E402


def _avisa_aqui(nome, uso):
    with warnings.catch_warnings(record=True) as avisos:
        warnings.simplefilter("always")
        resultado = uso()
    (aviso,) = [a for a in avisos if a.category is DeprecationWarning]
    assert nome in str(aviso.message)
    assert "MAJOR" in str(aviso.message)
    # stacklevel certo: o aviso aponta para quem usou o nome.
    assert aviso.filename == __file__
    return resultado


def test_all_datasets_avisa():
    conversor = LakeConverter()
    lista = _avisa_aqui("LakeConverter.all_datasets", conversor.all_datasets)
    assert lista == conversor.datasets()


def test_importar_nao_avisa():
    codigo = "import b3_fetcher, b3_fetcher.lake"
    subprocess.run(
        [sys.executable, "-W", "error::DeprecationWarning", "-c", codigo], check=True
    )
