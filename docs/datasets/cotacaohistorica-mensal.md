---
dataset:
  id: cotacaohistorica-mensal
  fonte: b3
  titulo: Cotações históricas da B3 — arquivos mensais (COTAHIST)
  resumo: Arquivos mensais legados do COTAHIST preservados no acervo bruto; os pregões contidos neles já integram o dataset anual `cotacaohistorica`.
  orgao: B3 S.A. - Brasil, Bolsa, Balcão
  pagina_oficial: https://www.b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/historico/mercado-a-vista/cotacoes-historicas/
  licenca: 'Não há licença aberta declarada. A página da série histórica diz que os dados são de propriedade exclusiva da B3, destinados estritamente à consulta informativa conforme os Termos e Condições de Uso (https://www.b3.com.br/pt_br/termos-de-uso-e-protecao-de-dados/termos-de-uso/), e veda a coleta automatizada'
  periodicidade: arquivo mensal (acervo preservado, sem nova coleta)
  cobertura:
    inicio: '2014-01'
    fim: '2026-12'
  unidade: um arquivo mensal compactado do COTAHIST
  granularidade:
    espacial: nacional (bolsa)
    temporal: mês
  formato_bruto: ZIP mensal com TXT de largura fixa (245 bytes por linha, Latin-1)
  lake:
    estado: so-bruto
    particoes: []
    chave: []
    colunas: null
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-22'
  versao_fetcher: 0.6.0
---

# Cotações históricas da B3 — arquivos mensais (COTAHIST) (`cotacaohistorica-mensal`)

## Resumo

Os arquivos mensais do COTAHIST são preservados apenas na camada bruta como registro histórico. O conversor não gera Parquet separado para eles porque todos os pregões contidos neles já estão consolidados no arquivo anual correspondente de [`cotacaohistorica`](cotacaohistorica.md).

## Ficha técnica

<!-- gerado:ficha -->

## Origem e coleta

- **Formato dos arquivos**: `.zip` contendo `.txt` de largura fixa (245 bytes por linha, Latin-1).
- **Situação da coleta**: acervo preservado de coleta anterior, sem nova coleta separada.
- **Nomenclatura local**: `<ano>/cotacaohistorica-mensal_AAAA-MM[@<carimbo>].zip`.

## Conteúdo

Cada arquivo traz os mesmos registros de cotação (tipo `01`) de um mês inteiro publicados pela B3 no layout COTAHIST. Para consulta e análise, utilize o dataset anual [`cotacaohistorica`](cotacaohistorica.md), que reúne todos os pregões do ano sem duplicação.

## Variáveis

Não se aplica: estes arquivos não geram tabela própria no lake. As variáveis do layout COTAHIST estão documentadas em [`cotacaohistorica`](cotacaohistorica.md).

## No lake

O dataset está só no bruto (`so-bruto`): o conversor marca cada arquivo mensal como `superado` no inventário sempre que o arquivo anual correspondente existe e o cobre, evitando duplicar os pregões no lake.

## Cuidados de uso

- Não some ou concatene os arquivos mensais com o anual [`cotacaohistorica`](cotacaohistorica.md), pois os pregões se repetem.

## Exemplos

Para consultar os pregões históricos no lake, use o dataset anual:

```bash
quantilica b3 convert -i ./data -o ./lake --dataset cotacaohistorica
```

## Referências

- [Séries históricas — B3](https://www.b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/historico/mercado-a-vista/cotacoes-historicas/)
- [Cotações históricas da B3 (`cotacaohistorica`)](cotacaohistorica.md)
