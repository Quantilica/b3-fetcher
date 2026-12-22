---
dataset:
  id: derivativos-agro
  fonte: b3
  titulo: Posições em aberto em derivativos agropecuários
  resumo: Contratos em aberto, por dia, dos derivativos listados do segmento AGRIBUSINESS da B3 (boi gordo, milho, café, soja e outros), com a variação diária.
  orgao: B3 S.A. - Brasil, Bolsa, Balcão
  pagina_oficial: https://b3.com.br/data/files/1E/D1/BA/58/C841B810E9C1AAA8AC094EA8/DerivativesOpenPositionFile%202023.pdf
  licenca: "Não informado pela fonte. O glossário diz que o arquivo é um dado regulatório divulgado conforme a política de dados regulatórios da B3; veja também os Termos e Condições de Uso (https://www.b3.com.br/pt_br/termos-de-uso-e-protecao-de-dados/termos-de-uso/)"
  periodicidade: diária, após o pregão (dias úteis)
  cobertura: {inicio: "2026-10", fim: em-curso}
  unidade: um instrumento (contrato com vencimento) do segmento AGRIBUSINESS em um dia
  granularidade: {espacial: nacional (bolsa), temporal: dia}
  formato_bruto: "CSV separado por ponto e vírgula, UTF-8, vírgula decimal, uma linha de cabeçalho; algumas respostas têm antes uma linha 'Status do Arquivo'"
  lake: {estado: convertido, particoes: [ano, mes, dia, contrato], chave: [data_posicao, codigo_negociacao], colunas: 17}
  unidades_de_medida:
    quantidade_contratos_em_aberto: contratos
    quantidade_variacao_contratos_em_aberto: contratos
    quantidade_coberta: "quantidade (sempre nula neste dataset)"
    quantidade_posicoes_bloqueadas: "posições (sempre nula neste dataset)"
    quantidade_descoberta: "quantidade (sempre nula neste dataset)"
    quantidade_total_posicoes: "posições (sempre nula neste dataset)"
    quantidade_tomadores: "clientes (sempre nula neste dataset)"
    quantidade_doadores: "clientes (sempre nula neste dataset)"
    quantidade_atual: "ações (sempre nula neste dataset)"
    valor_termo: "moeda não informada pela fonte (sempre nulo neste dataset)"
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-11-09
  versao_fetcher: 0.4.1
---

# Posições em aberto em derivativos agropecuários

## Resumo

O arquivo `DerivativesOpenPosition` da B3 traz, depois de cada pregão, as posições em aberto de todos os contratos de derivativos listados. O fetcher guarda o arquivo diário e o lake mantém só as linhas do segmento `AGRIBUSINESS`, particionadas por contrato (ativo-objeto). Serve para acompanhar o interesse aberto dos futuros e opções agropecuários.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `b3/derivativos-agro` |
| Órgão | B3 S.A. - Brasil, Bolsa, Balcão |
| Página oficial | https://b3.com.br/data/files/1E/D1/BA/58/C841B810E9C1AAA8AC094EA8/DerivativesOpenPositionFile%202023.pdf |
| Licença | Não informado pela fonte. O glossário diz que o arquivo é um dado regulatório divulgado conforme a política de dados regulatórios da B3; veja também os Termos e Condições de Uso (https://www.b3.com.br/pt_br/termos-de-uso-e-protecao-de-dados/termos-de-uso/) |
| Periodicidade | diária, após o pregão (dias úteis) |
| Cobertura | 2026-10 a em-curso |
| Unidade (uma linha) | um instrumento (contrato com vencimento) do segmento AGRIBUSINESS em um dia |
| Granularidade | espacial: nacional (bolsa); temporal: dia |
| Formato bruto | CSV separado por ponto e vírgula, UTF-8, vírgula decimal, uma linha de cabeçalho; algumas respostas têm antes uma linha 'Status do Arquivo' |
| Estado no lake | convertido |
| Partições | `ano`, `mes`, `dia`, `contrato` |
| Chave | `data_posicao`, `codigo_negociacao` |
| Colunas | 17 |
| Unidades de medida | `quantidade_contratos_em_aberto`: contratos; `quantidade_variacao_contratos_em_aberto`: contratos; `quantidade_coberta`: quantidade (sempre nula neste dataset); `quantidade_posicoes_bloqueadas`: posições (sempre nula neste dataset); `quantidade_descoberta`: quantidade (sempre nula neste dataset); `quantidade_total_posicoes`: posições (sempre nula neste dataset); `quantidade_tomadores`: clientes (sempre nula neste dataset); `quantidade_doadores`: clientes (sempre nula neste dataset); `quantidade_atual`: ações (sempre nula neste dataset); `valor_termo`: moeda não informada pela fonte (sempre nulo neste dataset) |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-11-09 |
| Versão do fetcher | 0.4.1 |

## Origem e coleta

- O serviço de arquivos da B3 entrega o arquivo em duas etapas: um pedido com o nome do arquivo (`DerivativesOpenPosition`) e a data devolve um token, e o download usa o token. Datas sem arquivo (fim de semana, feriado, data futura) respondem erro 400, que o fetcher ignora sem erro. O 400 é o mesmo para um nome de arquivo que a B3 mudou; por isso, quando o dataset fica 5 dias úteis seguidos sem arquivo, o `sync` acusa erro, com o dataset e a data de início.
- Por padrão o fetcher lista os últimos 5 dias úteis; o prazo é ajustável.
- No bruto, cada dia é `derivativos-agro_<AAAA-MM-DD>@<AAAAMMDD>.csv`, em que o carimbo repete a data do dado. Arquivos coletados antes da convenção do identificador não têm carimbo.
- Conferido em 2026-11-09 pela listagem do bruto: cinco dias (2026-10-29, 2026-10-30, 2026-11-03, 2026-11-04 e 2026-11-05). Não há histórico anterior a 2026-10-29 no bruto conferido.

## Conteúdo

- Unidade: um instrumento (ticker) em um dia. Duas amostras convertidas em 2026-11-09 (2026-10-29 e 2026-11-05) somam 1.489 linhas e 799 tickers; o ticker é único em cada dia.
- Contratos (valor de `codigo_ativo_objeto` e da partição `contrato`) nas amostras: BGI, CCM, CNL (uma linha), ETH, ICF e SJC.
- O arquivo original contém também outros segmentos (como `EQUITY CALL`, `EQUITY PUT` e `EQUITY FORWARD`); o conversor mantém só `AGRIBUSINESS`. Por isso as colunas de empréstimo e opções sobre ações (de `codigo_distribuicao` a `valor_termo`) ficam todas nulas neste dataset.
- Não há eras: o layout é o mesmo nas duas amostras.

## Variáveis

Descrições do glossário oficial da B3 para o arquivo `DerivativesOpenPosition` (versão de 05/10/2023). A coluna "Na fonte" traz o cabeçalho do CSV, e os nomes das colunas do lake vêm do contrato de colunas do fetcher. `ano`, `mes`, `dia` e `contrato` são partições e não estão no Parquet; `contrato` repete `codigo_ativo_objeto`.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `data_posicao` | `RptDt` | data | Data da posição em aberto, isto é, a data de referência do arquivo (AAAA-MM-DD na fonte). | — | 2026-10-29 a 2026-12-15 |
| `codigo_negociacao` | `TckrSymb` | texto | Código que identifica o instrumento negociado ou registrado em bolsa (ticker), como BGIF27. | — | 2026-10-29 a 2026-12-15 |
| `codigo_isin` | `ISIN` | texto | International Securities Identification Number do instrumento, com 12 caracteres. | — | 2026-10-29 a 2026-12-15 |
| `codigo_ativo_objeto` | `Asst` | texto | Código da mercadoria (ativo-objeto) associada ao instrumento, como BGI, CCM, ICF, SJC ou ETH; é o mesmo valor da partição contrato. | — | 2026-10-29 a 2026-12-15 |
| `codigo_vencimento` | `XprtnCd` | texto | Código de expiração do contrato, no formato MYY (mês e dois dígitos do ano, como F27) ou MYOA (mês, ano, código da opção e sequência alfanumérica). | — | 2026-10-29 a 2026-12-15 |
| `nome_segmento` | `SgmtNm` | texto | Nome do segmento do instrumento; o conversor mantém só AGRIBUSINESS. | — | 2026-10-29 a 2026-12-15 |
| `quantidade_contratos_em_aberto` | `OpnIntrst` | inteiro | Quantidade de contratos em aberto no fim do pregão. | contratos | 2026-10-29 a 2026-12-15 |
| `quantidade_variacao_contratos_em_aberto` | `VartnOpnIntrst` | inteiro | Variação da quantidade de contratos em aberto de um dia para o outro; pode ser negativa. | contratos | 2026-10-29 a 2026-12-15 |
| `codigo_distribuicao` | `DstrbtnId` | texto | Código de distribuição do papel; a fonte diz que não há distribuição de derivativos, e a coluna é sempre nula neste dataset. | — | 2026-10-29 a 2026-12-15 |
| `quantidade_coberta` | `CvrdQty` | inteiro | Quantidade coberta (empréstimo e opções sobre ações); sempre nula neste dataset. | — | 2026-10-29 a 2026-12-15 |
| `quantidade_posicoes_bloqueadas` | `TtlBlckdPos` | inteiro | Total de posições travadas (opções sobre ações); sempre nulo neste dataset. | — | 2026-10-29 a 2026-12-15 |
| `quantidade_descoberta` | `UcvrdQty` | inteiro | Quantidade descoberta (opções sobre ações); sempre nula neste dataset. | — | 2026-10-29 a 2026-12-15 |
| `quantidade_total_posicoes` | `TtlPos` | inteiro | Total de posições (opções sobre ações); sempre nulo neste dataset. | — | 2026-10-29 a 2026-12-15 |
| `quantidade_tomadores` | `BrrwrQty` | inteiro | Quantidade de clientes tomadores (empréstimo de ações); sempre nula neste dataset. | clientes | 2026-10-29 a 2026-12-15 |
| `quantidade_doadores` | `LndrQty` | inteiro | Quantidade de clientes doadores (empréstimo de ações); sempre nula neste dataset. | clientes | 2026-10-29 a 2026-12-15 |
| `quantidade_atual` | `CurQty` | inteiro | Quantidade de ações vinculadas a contratos em aberto (termo de ações); sempre nula neste dataset. | ações | 2026-10-29 a 2026-12-15 |
| `valor_termo` | `FwdPric` | decimal | Preço médio das posições em aberto (termo de ações), com duas casas decimais; moeda não informada pela fonte e sempre nulo neste dataset. | — | 2026-10-29 a 2026-12-15 |

## No lake

- Dataset `b3/derivativos-agro`, particionado por `ano`, `mes`, `dia` e `contrato`, um Parquet por contrato e dia.
- O Parquet é tipado (`quantilica.schema_version` 2), com o contrato de colunas `contratos/derivativos-agro.columns.toml` empacotado com o fetcher. Só as linhas com `SgmtNm = AGRIBUSINESS` entram; linhas sem ativo-objeto são descartadas.
- O arquivo é lido todo como texto (ticker e ISIN nunca viram número) e o contrato converte a data, as quantidades (`int32` para contratos, `int64` para as demais) e `valor_termo` (`decimal(18,2)`, vírgula decimal). Um valor que não converte derruba o arquivo quando passa de 0,1% das linhas de um contrato; abaixo disso vira nulo e é contado no rodapé (`quantilica.cast_nulls`).
- Uma coluna do CSV que o contrato não declara faz o arquivo falhar, com o nome da coluna na mensagem; o conversor também falha se o arquivo não tiver o cabeçalho esperado (por exemplo, uma página HTML no lugar do CSV).
- Nomes de coluna em português, pelo contrato (tabela acima).
- Esquema de referência (`derivativos-agro.schema.json`): 17 colunas, de uma conversão de três datas.

## Cuidados de uso

- **Nove colunas sempre nulas.** `codigo_distribuicao`, `quantidade_coberta`, `quantidade_posicoes_bloqueadas`, `quantidade_descoberta`, `quantidade_total_posicoes`, `quantidade_tomadores`, `quantidade_doadores`, `quantidade_atual` e `valor_termo` são nulas nas 1.489 linhas das amostras (2026-11-09). Elas pertencem a outros segmentos do mesmo arquivo.
- **Cobertura curta.** O bruto conferido só tem cinco dias; não há série histórica longa.
- **Sem arquivo em dias sem pregão.** Fim de semana e feriado não geram linhas.
- **Interesse aberto não é volume negociado.** `quantidade_contratos_em_aberto` é um estoque ao fim do dia.
- **Licença.** Não informada pela fonte; consulte os termos de uso da B3 antes de redistribuir.

## Exemplos

Contratos em aberto de boi gordo (`BGI`) por vencimento no último dia coletado:

```python
import polars as pl

d = pl.scan_parquet("lake/b3/derivativos-agro/**/*.parquet", hive_partitioning=True)
ultimo = d.select(pl.col("data_posicao").max()).collect().item()
bgi = (
    d.filter((pl.col("data_posicao") == ultimo) & (pl.col("codigo_ativo_objeto") == "BGI"))
    .select(
        "codigo_negociacao",
        "codigo_vencimento",
        "quantidade_contratos_em_aberto",
        "quantidade_variacao_contratos_em_aberto",
    )
    .sort("quantidade_contratos_em_aberto", descending=True)
    .collect()
)
```

## Referências

- Glossário do arquivo DerivativesOpenPosition (B3, 05/10/2023): https://b3.com.br/data/files/1E/D1/BA/58/C841B810E9C1AAA8AC094EA8/DerivativesOpenPositionFile%202023.pdf
- Termos e Condições de Uso da B3: https://www.b3.com.br/pt_br/termos-de-uso-e-protecao-de-dados/termos-de-uso/
