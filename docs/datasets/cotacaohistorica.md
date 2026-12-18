---
dataset:
  id: cotacaohistorica
  fonte: b3
  titulo: Cotações históricas da B3 (COTAHIST)
  resumo: Cotações diárias de cada papel-mercado negociado na bolsa desde 1986, com preços de abertura, máxima, mínima, média e último negócio, número de negócios, quantidade e volume, sem ajuste de proventos.
  orgao: B3 S.A. - Brasil, Bolsa, Balcão
  pagina_oficial: https://www.b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/historico/mercado-a-vista/cotacoes-historicas/
  licenca: "Não há licença aberta declarada. A página da série histórica diz que os dados são de propriedade exclusiva da B3, destinados estritamente à consulta informativa conforme os Termos e Condições de Uso (https://www.b3.com.br/pt_br/termos-de-uso-e-protecao-de-dados/termos-de-uso/), e veda a coleta automatizada"
  periodicidade: "arquivo anual, regerado ao longo do ano corrente; a página não declara a frequência"
  cobertura: {inicio: "1986-01", fim: em-curso}
  unidade: um papel-mercado em um pregão (registro 01 do arquivo)
  granularidade: {espacial: nacional (bolsa), temporal: dia de pregão}
  formato_bruto: "ZIP anual com TXT de largura fixa, 245 bytes por linha, Latin-1 (alguns registros recentes em UTF-8); registros 00, 01 e 99"
  lake: {estado: convertido, particoes: [ano], chave: [], colunas: 26}
  unidades_de_medida:
    codigo_tipo_registro: "código do tipo de registro (sempre 1)"
    codigo_tipo_mercado: "código (tabela TPMERC)"
    prazo_termo: "dias (texto de três caracteres)"
    valor_abertura: "moeda de simbolo_moeda, por unidade de cotação (veja fator_cotacao)"
    valor_maximo: "moeda de simbolo_moeda, por unidade de cotação"
    valor_minimo: "moeda de simbolo_moeda, por unidade de cotação"
    valor_medio: "moeda de simbolo_moeda, por unidade de cotação"
    valor_ultimo_negocio: "moeda de simbolo_moeda, por unidade de cotação"
    valor_melhor_oferta_compra: "moeda de simbolo_moeda, por unidade de cotação"
    valor_melhor_oferta_venda: "moeda de simbolo_moeda, por unidade de cotação"
    quantidade_negocios: negócios
    quantidade_titulos_negociados: títulos
    valor_total_negociado: "moeda de simbolo_moeda"
    valor_exercicio: "moeda de simbolo_moeda (opções) ou valor do contrato (termo secundário)"
    codigo_indice_correcao: "código (tabela INDOPC)"
    fator_cotacao: "1 = cotação unitária; 1000 = cotação por lote de mil"
    valor_exercicio_pontos: "pontos (1 ponto = 1/100 US$ nas opções referenciadas em dólar)"
    numero_distribuicao: "número de sequência"
  dados_pessoais: nenhum
  eras:
    - {desde: "1986-01", mudanca: "Início da série. Na amostra de 1986 o símbolo da moeda é CZ$ ou CR$ (campo moeda de referência); em 2012 e 2026 é R$"}
    - {desde: "1995-05", mudanca: "O campo CODISI passa a trazer o ISIN, segundo o layout (antes, código interno do papel, de 8 a 10 caracteres na amostra de 1986)"}
    - {desde: "2020-10", mudanca: "Revisão 2.0 do documento de layout (05/10/2020) atualiza a tabela de especificações (ESPECI)"}
    - {desde: "2026-10", mudanca: "Registros isolados passam a vir em UTF-8 dentro do arquivo Latin-1 (observado em 2026-10-22, nome resumido FROTA OCEÂNI); o conversor os lê como UTF-8"}
  revisado_em: 2026-11-09
  versao_fetcher: 0.4.1
---

# Cotações históricas da B3 (COTAHIST)

## Resumo

A série histórica de cotações da B3 traz o histórico de preços dos títulos negociados na bolsa desde 1986, na moeda e na forma de cotação da época, sem ajuste para inflação nem para proventos (dividendos, bonificações, direitos de subscrição). Cada linha é um papel-mercado em um pregão: ação à vista, fracionário, opção, termo, fundo imobiliário, BDR e outros. Serve para reconstituir preços, volumes e liquidez ao longo do tempo.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `b3/cotacaohistorica` |
| Órgão | B3 S.A. - Brasil, Bolsa, Balcão |
| Página oficial | https://www.b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/historico/mercado-a-vista/cotacoes-historicas/ |
| Licença | Não há licença aberta declarada. A página da série histórica diz que os dados são de propriedade exclusiva da B3, destinados estritamente à consulta informativa conforme os Termos e Condições de Uso (https://www.b3.com.br/pt_br/termos-de-uso-e-protecao-de-dados/termos-de-uso/), e veda a coleta automatizada |
| Periodicidade | arquivo anual, regerado ao longo do ano corrente; a página não declara a frequência |
| Cobertura | 1986-01 a em-curso |
| Unidade (uma linha) | um papel-mercado em um pregão (registro 01 do arquivo) |
| Granularidade | espacial: nacional (bolsa); temporal: dia de pregão |
| Formato bruto | ZIP anual com TXT de largura fixa, 245 bytes por linha, Latin-1 (alguns registros recentes em UTF-8); registros 00, 01 e 99 |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | — |
| Colunas | 26 |
| Unidades de medida | `codigo_tipo_registro`: código do tipo de registro (sempre 1); `codigo_tipo_mercado`: código (tabela TPMERC); `prazo_termo`: dias (texto de três caracteres); `valor_abertura`: moeda de simbolo_moeda, por unidade de cotação (veja fator_cotacao); `valor_maximo`: moeda de simbolo_moeda, por unidade de cotação; `valor_minimo`: moeda de simbolo_moeda, por unidade de cotação; `valor_medio`: moeda de simbolo_moeda, por unidade de cotação; `valor_ultimo_negocio`: moeda de simbolo_moeda, por unidade de cotação; `valor_melhor_oferta_compra`: moeda de simbolo_moeda, por unidade de cotação; `valor_melhor_oferta_venda`: moeda de simbolo_moeda, por unidade de cotação; `quantidade_negocios`: negócios; `quantidade_titulos_negociados`: títulos; `valor_total_negociado`: moeda de simbolo_moeda; `valor_exercicio`: moeda de simbolo_moeda (opções) ou valor do contrato (termo secundário); `codigo_indice_correcao`: código (tabela INDOPC); `fator_cotacao`: 1 = cotação unitária; 1000 = cotação por lote de mil; `valor_exercicio_pontos`: pontos (1 ponto = 1/100 US$ nas opções referenciadas em dólar); `numero_distribuicao`: número de sequência |
| Dados pessoais | nenhum |
| Eras | 1986-01: Início da série. Na amostra de 1986 o símbolo da moeda é CZ$ ou CR$ (campo moeda de referência); em 2012 e 2026 é R$; 1995-05: O campo CODISI passa a trazer o ISIN, segundo o layout (antes, código interno do papel, de 8 a 10 caracteres na amostra de 1986); 2020-10: Revisão 2.0 do documento de layout (05/10/2020) atualiza a tabela de especificações (ESPECI); 2026-10: Registros isolados passam a vir em UTF-8 dentro do arquivo Latin-1 (observado em 2026-10-22, nome resumido FROTA OCEÂNI); o conversor os lê como UTF-8 |
| Revisado em | 2026-11-09 |
| Versão do fetcher | 0.4.1 |

## Origem e coleta

- O fetcher baixa `COTAHIST_A<ano>.zip` do endereço de distribuição oficial da série histórica, um por ano, de 1986 até o ano corrente. O arquivo de 1985 não existe na fonte.
- No bruto, cada ano é `cotacaohistorica_<AAAA>@<AAAAMMDD>.zip`. O sufixo é a data do cabeçalho `Last-Modified` do arquivo na fonte (ou a data da coleta, quando ela não vem); cada versão nova do arquivo fica como um arquivo distinto.
- Conferido em 2026-11-09 pela listagem do bruto: um arquivo por ano de 1986 a 2025 e, em 2026, seis versões (de 2026-10-27 a 2026-11-04). Sem lacunas de anos.
- O ZIP tem um TXT (nos arquivos antigos, um membro único sem extensão). O conversor lê só os registros `01`; os registros `00` (cabeçalho) e `99` (rodapé, com o total de registros) são descartados.

## Conteúdo

- Unidade: um papel-mercado em um pregão. Para o mesmo código de negociação pode haver linhas em mercados diferentes (por exemplo, à vista e fracionário), identificados por `codigo_tipo_mercado` e `codigo_bdi`.
- Amostras convertidas em 2026-11-09 (não são a série completa): 1986 com 177.981 linhas (248 pregões), 2012 com 330.633 (246 pregões) e 2026 com 3.398.579 (210 pregões, de 2026-01-02 a 2026-11-04, versão de 04/11).
- A data de cada linha pertence ao ano do arquivo nas três amostras (nenhuma linha fora do ano).
- Eras: veja o cabeçalho. A mudança da moeda nos primeiros anos aparece no campo `simbolo_moeda`; a B3 entrega o valor na moeda da época, sem conversão.

## Variáveis

Descrições e códigos vêm do documento oficial "Layout do arquivo - Cotações Históricas", revisão de 05/10/2020 ([SeriesHistoricas_Layout.pdf](https://www.b3.com.br/data/files/33/67/B9/50/D84057102C784E47AC094EA8/SeriesHistoricas_Layout.pdf)). A coluna "Na fonte" traz o nome do campo no layout. Os campos com vírgula implícita no arquivo viram decimal exato, e os nomes das colunas vêm do contrato de colunas do fetcher. A coluna `ano` é a partição e não está no Parquet.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_tipo_registro` | `TIPREG` | texto | Tipo de registro do arquivo; fixo 01 no layout (só os registros 01, de cotação, entram no lake), gravado como 1. | — | 1986 a 2026 |
| `data_pregao` | `DATA` | data | Data do pregão (AAAAMMDD na fonte). | — | 1986 a 2026 |
| `codigo_bdi` | `CODBDI` | texto | Código BDI, usado para classificar os papéis no Boletim Diário de Informações, com dois caracteres como a fonte publica (02 é o lote padrão); tabela CODBDI do layout. | — | 1986 a 2026 |
| `codigo_negociacao` | `CODNEG` | texto | Código de negociação do papel (ticker, como PETR4), com até 12 caracteres. | — | 1986 a 2026 |
| `codigo_tipo_mercado` | `TPMERC` | texto | Código do mercado em que o papel está cadastrado, como o arquivo grava, com três posições e zeros à esquerda (`010`): 010 vista, 012 exercício de opções de compra, 013 exercício de opções de venda, 017 leilão, 020 fracionário, 030 termo, 050 futuro com retenção de ganho, 060 futuro com movimentação contínua, 070 opções de compra, 080 opções de venda (tabela TPMERC do layout, que lista os códigos sem zeros à esquerda; os dados trazem também 021, que a tabela não define). | — | 1986 a 2026 |
| `nome_resumido_empresa` | `NOMRES` | texto | Nome resumido da empresa emissora do papel, truncado pela fonte em 12 caracteres, com espaços repetidos reduzidos a um. | — | 1986 a 2026 |
| `codigo_especificacao` | `ESPECI` | texto | Especificação do papel (ON, PN, UNT, CI, BDR...), com o nível de governança quando há (ON NM, PN N1); tabela ESPECI do layout, que cobre só parte dos valores. | — | 1986 a 2026 |
| `prazo_termo` | `PRAZOT` | texto | Prazo em dias do mercado a termo, como a fonte publica (três caracteres, como 030). Nulo quando o campo vem em branco, que é o caso fora do termo e das opções. Fica como texto porque, em 268 registros de 1986 a 1991, o campo traz bytes binários em vez de dígitos, e a conversão em número os perderia. | dias | 1986 a 2026 |
| `simbolo_moeda` | `MODREF` | texto | Símbolo da moeda de referência usada na data do pregão (CZ$, CR$, NCZ$ nas épocas antigas e R$ hoje). | — | 1986 a 2026 |
| `valor_abertura` | `PREABE` | decimal | Preço de abertura do papel-mercado no pregão. A fonte grava duas casas decimais implícitas, na moeda da época e por unidade de cotação (veja fator_cotacao). | moeda de simbolo_moeda, por unidade de cotação | 1986 a 2026 |
| `valor_maximo` | `PREMAX` | decimal | Preço máximo do papel-mercado no pregão, na moeda da época e por unidade de cotação. | moeda de simbolo_moeda, por unidade de cotação | 1986 a 2026 |
| `valor_minimo` | `PREMIN` | decimal | Preço mínimo do papel-mercado no pregão, na moeda da época e por unidade de cotação. | moeda de simbolo_moeda, por unidade de cotação | 1986 a 2026 |
| `valor_medio` | `PREMED` | decimal | Preço médio do papel-mercado no pregão, na moeda da época e por unidade de cotação. | moeda de simbolo_moeda, por unidade de cotação | 1986 a 2026 |
| `valor_ultimo_negocio` | `PREULT` | decimal | Preço do último negócio do papel-mercado no pregão (o fechamento), na moeda da época e por unidade de cotação. | moeda de simbolo_moeda, por unidade de cotação | 1986 a 2026 |
| `valor_melhor_oferta_compra` | `PREOFC` | decimal | Preço da melhor oferta de compra do papel-mercado; 0,00 quando não há oferta. | moeda de simbolo_moeda, por unidade de cotação | 1986 a 2026 |
| `valor_melhor_oferta_venda` | `PREOFV` | decimal | Preço da melhor oferta de venda do papel-mercado; 0,00 quando não há oferta. | moeda de simbolo_moeda, por unidade de cotação | 1986 a 2026 |
| `quantidade_negocios` | `TOTNEG` | inteiro | Número de negócios efetuados com o papel-mercado no pregão. | negócios | 1986 a 2026 |
| `quantidade_titulos_negociados` | `QUATOT` | inteiro | Quantidade total de títulos negociados neste papel-mercado no pregão. | títulos | 1986 a 2026 |
| `valor_total_negociado` | `VOLTOT` | decimal | Volume financeiro total dos títulos negociados neste papel-mercado no pregão, na moeda da época. | moeda de simbolo_moeda | 1986 a 2026 |
| `valor_exercicio` | `PREEXE` | decimal | Preço de exercício para o mercado de opções ou valor do contrato para o mercado de termo secundário. | moeda de simbolo_moeda | 1986 a 2026 |
| `codigo_indice_correcao` | `INDOPC` | texto | Código do indicador de correção dos preços de exercício ou dos valores de contrato (opções e termo secundário), sem zeros à esquerda: 1 US$, 2 TJLP, 8 IGP-M, 9 URV (tabela INDOPC do layout); 0 quando não há correção, valor que a tabela não define. | — | 1986 a 2026 |
| `data_vencimento` | `DATVEN` | data | Data de vencimento para os mercados de opções ou termo secundário (AAAAMMDD na fonte). As linhas sem vencimento trazem 9999-12-31, que a fonte não define. | — | 1986 a 2026 |
| `fator_cotacao` | `FATCOT` | inteiro | Fator de cotação do papel: 1 é cotação unitária e 1000 é cotação por lote de mil ações; os dados trazem também 10, 100, 10000 e 1000000 e, raras vezes, 0, que o layout não descreve. | — | 1986 a 2026 |
| `valor_exercicio_pontos` | `PTOEXE` | decimal | Preço de exercício em pontos para opções referenciadas em dólar, ou valor do contrato em pontos para o termo secundário (1 ponto equivale a 1/100 US$); seis casas decimais implícitas na fonte. | pontos | 1986 a 2026 |
| `codigo_isin` | `CODISI` | texto | Código do papel no sistema ISIN (12 caracteres) a partir de 15/05/1995; antes, código interno do papel. | — | 1986 a 2026 |
| `numero_distribuicao` | `DISMES` | inteiro | Número de distribuição do papel: sequência do papel correspondente ao estado de direito vigente. | — | 1986 a 2026 |

## No lake

- Dataset `b3/cotacaohistorica`, particionado por `ano`; um Parquet por versão do arquivo.
- A partição `ano` vem do nome do arquivo (`..._A<ano>` ou o ano no nome), não da coluna `data_pregao`.
- O Parquet é tipado (`quantilica.schema_version` 2), com o contrato de colunas `contratos/cotacaohistorica.columns.toml` empacotado com o fetcher. Só os registros `01` entram. Campos de texto são aparados e têm espaços repetidos reduzidos a um; texto em branco vira nulo; campos numéricos em branco viram nulo; qualquer valor que não caiba no tipo do layout faz a conversão do arquivo falhar, em vez de virar nulo.
- Datas viram `date`; campos com vírgula implícita viram decimal exato (`decimal(18,2)`, e `decimal(18,6)` nos pontos de exercício), nunca ponto flutuante; contagens viram `int32` ou `int64`.
- Códigos (`codigo_bdi`, `codigo_negociacao`, `codigo_isin`) e a especificação ficam como texto. O `codigo_tipo_mercado` mantém as três posições do arquivo (`010`, não `10`), como o `codigo_bdi` mantém `02`; as tabelas TPMERC e BDI do layout listam os mesmos códigos sem zeros à esquerda (`10`, `2`), então a junção com elas pede `lpad`. Os outros códigos que o layout declara numéricos (`codigo_indice_correcao`, `codigo_tipo_registro`) são gravados como texto sem zeros à esquerda (`1`, não `01`).
- `prazo_termo` fica como texto de três caracteres (`030`) porque, em 268 registros de 1986 a 1991, o campo traz bytes binários em vez de dígitos; o texto os preserva.
- Os registros vêm em Latin-1; o conversor trata como UTF-8 as poucas linhas que, lidas em Latin-1, passariam de 245 caracteres e decodificam em UTF-8 com exatamente 245.
- O esquema de referência (`cotacaohistorica.schema.json`) tem 26 colunas, gerado de uma conversão das amostras de 1986, 2012 e 2026.

## Cuidados de uso

- **Sem ajuste de proventos.** A fonte avisa que as cotações são fornecidas na moeda e forma de cotação da época, sem ajuste para inflação nem para proventos (dividendos, bonificações, subscrição). Retornos calculados direto do preço de fechamento erram nos dias de desdobramentos, grupamentos e proventos.
- **Moeda da época.** Em 1986 as amostras trazem `CZ$` e `CR$`; compare preços entre épocas só depois de converter moedas.
- **Cotação por lote.** Quando `fator_cotacao` é 1000, o preço é por lote de mil; divida o preço pelo fator para obter o preço unitário. Em 2026 há linhas com fatores 100, 10000 e 1000000 que o layout não descreve (evidência: amostra de 2026, 2026-11-09).
- **Uma ação, várias linhas.** O mesmo papel pode aparecer em mercados diferentes. Para o preço de um papel no mercado à vista em lote padrão, filtre `codigo_tipo_mercado = '010'` e `codigo_bdi = '02'`; no PETR4 de 2026 isso dá uma linha por pregão (210 linhas em 210 pregões, amostra de 2026-11-09).
- **Códigos fora das tabelas do layout.** Nas amostras há códigos de BDI que a tabela da revisão de 05/10/2020 não lista: `30` (5 linhas em 2012) e `34`, `36`, `35`, `93`, `13` e `92` em 2026; e o tipo de mercado `21` (2.106 linhas em 2026). Não atribuímos significado a eles; a fonte não os descreve nesse documento.
- **Especificação além da tabela.** As amostras trazem especificações como `ON NM`, `PN N1`, `UNT N2` e `DRN` que não constam da tabela anexa; a tabela do layout cobre só parte dos valores (em 2026, 2.930.502 de 3.398.579 linhas têm valor fora da tabela distribuída com o fetcher).
- **Tabelas auxiliares do fetcher.** O fetcher distribui cópias das tabelas do layout (`codbdi`, `especi`, `indopc`, `tpmerc`) em `read_dimension`. A cópia de `especi` (100 valores) difere da revisão de 05/10/2020: não tem, por exemplo, `CI ATZ`, `FIDC` nem `ON ATZ`, e traz `PNF`, `PNG` e `PNH`, que a revisão não lista; a descrição de alguns valores `... P` está truncada. Não use essas cópias como referência única.
- **Vencimento 9999-12-31.** Linhas sem vencimento trazem essa data; descarte-a antes de calcular prazos.
- **Chave.** Não há chave única simples: na amostra de 1986, combinar data, símbolo, mercado, BDI, especificação, prazo, vencimento, preço de exercício e ISIN deixa uma duplicata; em 2012 e 2026 essa combinação é única.
- **Dado suspeito na fonte.** Na amostra de 1986 há uma linha com preço máximo menor que o mínimo, e em 2026, 51 linhas com preço do último negócio igual a zero. Nenhuma foi corrigida.
- **Termos de uso.** Veja os termos citados na licença antes de redistribuir.

## Exemplos

Fechamento de PETR4 no mercado à vista em lote padrão, preço unitário (divide pelo fator de cotação):

```python
import polars as pl

cot = pl.scan_parquet("lake/b3/cotacaohistorica/**/*.parquet", hive_partitioning=True)
petr4 = (
    cot.filter(
        (pl.col("codigo_negociacao") == "PETR4")
        & (pl.col("codigo_tipo_mercado") == "010")
        & (pl.col("codigo_bdi") == "02")
        & (pl.col("ano") == 2026)
    )
    .select(
        "data_pregao",
        (pl.col("valor_ultimo_negocio") / pl.col("fator_cotacao")).alias("fechamento"),
    )
    .sort("data_pregao")
    .collect()
)
```

## Referências

- Página da série histórica: https://www.b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/historico/mercado-a-vista/cotacoes-historicas/
- Layout do arquivo de cotações históricas (revisão de 05/10/2020): https://www.b3.com.br/data/files/33/67/B9/50/D84057102C784E47AC094EA8/SeriesHistoricas_Layout.pdf
- Termos e Condições de Uso da B3: https://www.b3.com.br/pt_br/termos-de-uso-e-protecao-de-dados/termos-de-uso/
