# b3-fetcher: Cotações Históricas (COTAHIST), derivativos agro e carteiras de índices da B3

![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg?style=flat-square) ![Python](https://img.shields.io/badge/python-3.12+-blue.svg?style=flat-square)

**b3-fetcher** é uma biblioteca Python para download, extração, leitura em Polars e conversão para o lake Hive em Parquet de dados públicos da B3 (Brasil, Bolsa, Balcão).

## Sobre

O `b3-fetcher` coleta três conjuntos de dados da B3 e os converte para o lake Hive em Parquet:

- **`cotacaohistorica` (COTAHIST):** série histórica de cotações dos títulos negociados na bolsa desde 1986, sem ajuste de proventos, publicada em arquivos ZIP anuais (`COTAHIST_A<ano>.zip`) com um TXT de largura fixa (245 bytes por linha, registros `00`/`01`/`99`).
- **`derivativos-agro`:** posições em aberto de derivativos do segmento `AGRIBUSINESS` (`DerivativesOpenPosition`, CSV diário em duas etapas via token).
- **`indices-carteiras`:** composição teórica e pesos vigentes dos índices IBOV, IBRX100, SMLL, IDIV, IFIX e IFIL (`GetPortfolioDay`, JSON).

**Renomeação do bruto.** O pacote declara a regra de renomeação para a convenção do identificador (ponto de entrada `quantilica.renomeacoes`, `b3_fetcher.renomeacoes:renomear`), usada pelo aplicador de renomeação do bruto: `derivativos_agro` e `indices_carteiras` viram `derivativos-agro` e `indices-carteiras`, e os arquivos passam a `<pasta>_<AAAA-MM-DD>[_<índice>][@<carimbo>].<ext>`. As pastas legadas `cotacaohistorica-diario` e `cotacaohistorica-mensal` (coleta antiga de 2014 a abril de 2023) mantêm o nome e trocam o prefixo do arquivo pela pasta e o token por `AAAA-MM-DD` e `AAAA-MM`. O COTAHIST anual (`cotacaohistorica/`) não muda. A coleta grava os nomes novos, e o conversor do lake os lê (e, até o bruto ser renomeado, ainda lê os antigos). A sigla do índice vai em minúsculas no nome do arquivo e em maiúsculas na partição `indice=` do lake.

Esta biblioteca faz parte do ecossistema Quantilica. O escopo é **download + leitura + conversão para o lake + manifest**: a carga em banco de dados pertence à camada de aplicação/loader, não ao fetcher.

## Instalação

```bash
# Via CLI unificada (recomendado)
quantilica install b3

# Com suporte a leitura em Polars e conversão para o lake Parquet
quantilica install b3 --extra analysis
```

Ou como dependência em projetos com `uv`:

```bash
uv add b3-fetcher --index https://index.quantilica.com/simple/
uv add 'b3-fetcher[analysis]' --index https://index.quantilica.com/simple/
```

**Requisitos:** Python 3.12+

## Documentação

Para instruções completas de uso, arquitetura e referência da CLI e da API, consulte a documentação oficial:

**[https://docs.quantilica.com](https://docs.quantilica.com)**

## Contrato de colunas do lake

O Parquet do lake é **tipado** e tem nomes descritivos em português (`CODNEG` → `codigo_negociacao`; `PREULT` → `valor_ultimo_negocio`; `OpnIntrst` → `quantidade_contratos_em_aberto`). Cada dataset tem um contrato de colunas, o arquivo `contratos/<dataset_id>.columns.toml` empacotado com o fetcher e lido por `b3_fetcher.lake.contrato(dataset_id)`. Ele é a fonte única de nomes e tipos: diz o nome da coluna no lake, o nome na fonte (o campo do layout do COTAHIST, o cabeçalho do CSV ou a chave do JSON), o tipo, a descrição e a unidade que alimentam a documentação. O rodapé do Parquet registra `quantilica.schema_version`, `quantilica.contract.version` e a contagem de valores que viraram nulo por falha de conversão (`quantilica.cast_nulls`).

- Datas viram `date`, valores monetários e campos de vírgula implícita viram `decimal` exato, contagens viram inteiro e códigos ficam como texto. O COTAHIST continua lido com conversão estrita: um campo numérico ou de data inválido derruba o arquivo.
- Uma coluna da fonte que o contrato não declara **faz a conversão do arquivo falhar**, com o nome da coluna na mensagem: declare-a no contrato (e suba `contract_version`) antes de reconverter.
- Um valor que não converte para o tipo derruba o arquivo quando passa de 0,1% das linhas; abaixo disso vira nulo e é contado no rodapé.
- Mudar o contrato (versão ou conteúdo) faz o próximo `convert` reconverter os arquivos, sem `--force`.

## Documentação dos dados

O que cada dataset contém, de onde vem, como chega ao lake e os cuidados de uso: [docs/README.md](docs/README.md).

## Licença

MIT — veja [LICENSE](LICENSE).
