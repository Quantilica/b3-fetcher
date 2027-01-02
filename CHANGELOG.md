# Changelog

Todas as mudanças notáveis deste projeto serão documentadas neste arquivo.

O formato segue [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/),
e este projeto adere ao [Semantic Versioning](https://semver.org/lang/pt-BR/).

## [0.8.0] - 2027-01-01

### Descontinuado

- **`LakeConverter.all_datasets` emite `DeprecationWarning` quando usado** e será removido na próxima versão MAJOR. Use `LakeConverter.datasets`, que devolve a mesma lista.

## [0.7.2] - 2027-01-01

### Alterado

- **O que era cópia local passa a vir do `quantilica-core` e do `quantilica-analytics` (kit do fetcher).** `cli.py` usa `load_host_app`/`standalone_main`; o `convert` do plugin vem de `lazy_lake_convert`; `contrato()` e a mensagem de erro em uma linha usam `load_packaged_contract` e `one_line` do `quantilica-analytics`; o `ConvertResult` local dá lugar ao de `quantilica.analytics.lake`. Os testes de molde (identidade, CLI autônoma, `convert` sem o extra e documentação) viram uma classe de `quantilica.core.testing`; o que é próprio da fonte continua nos testes daqui. Nada muda na saída dos comandos; a CLI autônoma deixa de alterar `sys.argv`. Os pisos sobem para `quantilica-core>=0.45.0` e `quantilica-analytics>=0.25.0`.

## [0.7.1] - 2026-12-23

### Corrigido

- **O COTAHIST anual do ano novo não vira erro de coleta em janeiro.** O catálogo gera o arquivo do ano corrente em 1º de janeiro, mas a B3 só o publica depois do primeiro pregão; a entrada do ano corrente passa a levar `pending_publication` nos primeiros 30 dias do ano (o 404 vira "ainda não publicado", sem efeito no código de saída). Passada a folga, o 404 volta a ser erro. Um teste passa a recusar ano final literal em `catalog*.py`.

## [0.7.0] - 2026-12-22

### Adicionado

- **Contrato de colunas por dataset** (`src/b3_fetcher/contratos/<dataset_id>.columns.toml`, empacotado com o fetcher e lido por `b3_fetcher.lake.contrato()`): nomes descritivos, nome na fonte, tipo, descrição e unidade de cada coluna de `cotacaohistorica`, `derivativos-agro` e `indices-carteiras`. A tabela Variáveis das páginas em `docs/datasets/` passa a derivar dele.
- `read_records(..., source_names=True)` devolve as colunas com os nomes dos campos do layout (`DATA`, `CODNEG`, `PREABE`...), como o contrato as casa.

### Corrigido

- `cotacaohistorica.codigo_tipo_mercado` mantém as três posições do arquivo (`010`, `012`, `070`...), como `codigo_bdi` mantém `02`; antes saía sem zeros à esquerda (`10`), o que a descrição dizia mas o layout (`N(03)`) e a norma de códigos não pedem. **Muda o valor da coluna:** quem filtrava `codigo_tipo_mercado = '10'` passa a filtrar `'010'`. `contract_version` sobe para 3 (reconverte o dataset). `read_records(..., source_names=True)`, a leitura do lake, devolve `TPMERC` como texto; sem `source_names` o campo segue inteiro (`tipo_mercado_id`).

### Alterado

- **BREAKING (para quem lê o lake): os nomes das colunas mudam** (`contract_version` 2, `quantilica.schema_version` 2); os tipos ficam como eram, salvo os códigos e os decimais. `cotacaohistorica`: `data` → `data_pregao`, `simbolo` → `codigo_negociacao`, `bdi_id` → `codigo_bdi`, `tipo_mercado_id` → `codigo_tipo_mercado` (agora texto, com as três posições do arquivo: `010`, não `10`), `especificacao_id` → `codigo_especificacao`, `indice_correcao_id` → `codigo_indice_correcao` (agora texto), `tipreg` → `codigo_tipo_registro` (agora texto), `prazo` → `prazo_termo`, `preco_*` → `valor_*` (`decimal(18,2)`, antes `decimal(13,2)`), `volume_negociado` → `valor_total_negociado`, `codisi` → `codigo_isin`, `dismes` → `numero_distribuicao`, `nome_resumido` → `nome_resumido_empresa`; `quantidade_negocios`, `fator_cotacao` e `dismes` passam a `int32`. `derivativos-agro`: `data_referencia` → `data_posicao`, `ticker` → `codigo_negociacao`, `ativo_objeto` → `codigo_ativo_objeto`, `segmento` → `nome_segmento`, `contratos_em_aberto` → `quantidade_contratos_em_aberto` (`int32`), `qtd_*` e `total_*` → `quantidade_*`, `id_distribuicao` → `codigo_distribuicao`, `preco_termo` → `valor_termo` (`decimal(18,2)`, antes `decimal(28,8)`). `indices-carteiras`: `ticker` → `codigo_negociacao`, `nome` → `nome_ativo`, `especie` → `especie_papel`, `participacao_pct` → `percentual_participacao`, `qtd_teorica` → `quantidade_teorica`, `qtd_teorica_total` → `quantidade_teorica_total`, `segmento` → `nome_segmento`. Texto em branco passa a ser nulo (antes, `""`). Um lake gerado por versões anteriores precisa ser reconstruído (`convert --force` não basta: misturaria colunas antigas e novas).
- Uma coluna da fonte que o contrato não declara (um campo novo no CSV de derivativos) faz a conversão do arquivo falhar, com o nome da coluna na mensagem; antes ela era gravada como texto.
- `read_derivativos_agro` devolve as colunas como texto, com os nomes do cabeçalho da fonte (`RptDt`, `TckrSymb`...); a conversão de tipos é do contrato. `read_indice` devolve as chaves do JSON (`cod`, `part`...) e as do cabeçalho com o prefixo `header.`.
- A mensagem de erro de conversão de um arquivo passa a ter todas as linhas do erro do motor (antes, só a primeira), para que a coluna que falhou apareça.
- **`indices-carteiras.data_carteira` passa a ser lida pelo contrato.** A data do cabeçalho da resposta (`dd/mm/aa`, ano de dois dígitos) deixa de ser convertida por `read_indice`, que agora devolve o texto como a B3 o escreve: o contrato declara `formato = ["dmy", "dmy2"]` com `pivo_ano = 50` (00 a 49 valem 2000 a 2049; 50 a 99, 1950 a 1999). O valor no Parquet é o mesmo; uma data inválida (`31/02/26`, ou um formato de outra grafia) deixa de ser um `ValueError` do leitor e vira falha de cast do contrato, que derruba o arquivo. `contract_version` de `indices-carteiras` sobe para 3, o que reconverte o dataset sem `--force`. Requer um `quantilica-analytics` com o formato `dmy2` e `pivo_ano` (o piso é fixado na release).
- O extra `analysis` passa a depender de um `quantilica-analytics` (e de um `quantilica-core`) com contrato de colunas tipado (`DataContract.from_toml`, `SCHEMA_VERSION`); os pisos de versão são fixados na release.
- **Ids em kebab para os dois datasets diários.** O grupo do catálogo, a pasta do bruto e o dataset do lake passam a ter o mesmo nome, na gramática dos identificadores: `derivativos_agro` vira `derivativos-agro` e `indices_carteiras` vira `indices-carteiras`. O `alias` do `_dataset.json` não muda (o id com `-` trocado por `_`), e o `cotacaohistorica` não muda. Os ids antigos deixam de valer como grupo do `list`/`sync` e como argumento de `convert --dataset`. As páginas e os esquemas de referência dos dados foram renomeados, e a verificação de `docs/` passa em modo estrito.
- **Nome dos arquivos diários.** A coleta passa a gravar `derivativos-agro/<ano>/derivativos-agro_<AAAA-MM-DD>@<AAAAMMDD>.csv` e `indices-carteiras/<ano>/indices-carteiras_<AAAA-MM-DD>_<índice>@<AAAAMMDD>.json`, em que o índice é a sigla em minúsculas (`ibov`, `ibrx100`) e o carimbo repete a data do dado (o arquivo do dia é final e o endpoint não tem `HEAD`). O id de cada entrada é o nome do arquivo sem o carimbo e a extensão. Um arquivo do mesmo dia já gravado, com ou sem carimbo, é o arquivo da entrada: o dia não ganha uma segunda versão.
- **O lake lê os nomes novos.** O dataset e a partição saem da pasta e do nome novos: `derivativos-agro_AAAA-MM-DD` e `indices-carteiras_AAAA-MM-DD_<índice>`, com o carimbo ignorado. A partição `indice=` continua com a sigla em maiúsculas (`IBOV`, `IBRX100`...): é o dado, e só o nome do arquivo leva o slug. O COTAHIST diário e o mensal (`cotacaohistorica-diario_AAAA-MM-DD`, `cotacaohistorica-mensal_AAAA-MM`) continuam sem Parquet próprio, por estarem contidos no anual do mesmo ano. A conferência de dias sem arquivo (`daily_dates`) lê os nomes novos, e o manifesto lateral conta como o arquivo.
- **Transição.** Até o bruto ser renomeado pela regra de renomeação, o conversor ainda lê as pastas e os nomes antigos (`derivativos_agro/`, `indices_carteiras/`, `cotacaohistorica_AAAAMMDD` e `cotacaohistorica_AAAAMM` nas pastas do COTAHIST diário e mensal), com o dataset e a partição dos nomes novos, e a coleta não baixa de novo um dia que a pasta antiga já tem. Se o mesmo dia existe nos dois nomes, vale o nome novo e o antigo é ignorado (aparece como `superado` no `inventory()`), para não duplicar linhas. Esse código está marcado para remoção, junto com o teste dele, quando o bruto de todas as instalações estiver renomeado.
- **Atualização do acervo existente (obrigatória).** (1) Renomeie o bruto com a regra de `renomeacoes` **antes do primeiro `sync`** com esta versão: sem isso a coleta passa a gravar nas pastas novas, com o acervo ainda nas antigas. (2) Reconstrua do zero o lake de `derivativos-agro` e `indices-carteiras`: a chave do arquivo bruto faz parte do nome do Parquet, e os datasets mudam de pasta e de nome de view (`derivativos_agro` e `indices_carteiras` deixam de ser declarados).

## [0.6.0] - 2026-12-09

### Adicionado

- `b3_fetcher.renomeacoes.renomear` e ponto de entrada `quantilica.renomeacoes` (`b3`): regra de renomeação do bruto para a convenção do identificador. `derivativos_agro` vira `derivativos-agro` e `indices_carteiras` vira `indices-carteiras`; o arquivo passa a `<pasta>_<AAAA-MM-DD>[_<índice em kebab minúsculo>][@<carimbo>].<ext>`. Arquivos sem carimbo continuam sem ele (o carimbo não se inventa); `cotacaohistorica` e os nomes já novos não mudam; qualquer caminho sob uma pasta legada, em qualquer profundidade, que não casa com o padrão é erro (`ValueError`). A coleta (`storage.py`) ainda grava os nomes antigos; a troca vem numa versão seguinte, junto com a leitura dos nomes novos pelo conversor do lake.
- Regra de renomeação para as pastas legadas do COTAHIST: `cotacaohistorica-diario/<ano>/cotacaohistorica_<AAAAMMDD>@<c>.<ext>` passa a `cotacaohistorica-diario/<ano>/cotacaohistorica-diario_<AAAA-MM-DD>@<c>.<ext>` e `cotacaohistorica-mensal/<ano>/cotacaohistorica_<AAAAMM>@<c>.<ext>` a `cotacaohistorica-mensal/<ano>/cotacaohistorica-mensal_<AAAA-MM>@<c>.<ext>` (prefixo = pasta, token com hífens; a pasta não muda). Fora do padrão nessas pastas é `ValueError`; o nome já novo e o `cotacaohistorica/` anual dão `None`. O formato do diário e o do mensal foram conferidos contra os nomes reais do acervo (diário e mensal de 2014 a abril de 2023).
- `test_nomes_reais_do_bruto` lê todas as pastas do bruto real indicado em `B3_RAW_DIR` (sem supor a lista; sem a variável, é pulado) e exige nenhum par colidindo, todo nome novo na gramática do identificador e prefixo = pasta.
- Teste da saída do `convert` sem o extra `analysis`.

## [0.5.4] - 2026-11-28

### Corrigido

- **Dataset que só recebe 400 da B3 por vários dias úteis vira erro.** O `400` do endpoint de arquivos diários vale para fim de semana, feriado, data futura e nome de arquivo desconhecido; se a B3 renomeasse o arquivo, o dataset sumiria para sempre com saída 0. Ao fim do `sync`, o dataset cujo último `400` fecha 5 dias úteis seguidos sem arquivo (`MAX_BUSINESS_DAYS_WITHOUT_FILE`; fim de semana não conta, o 5 absorve feriados em dia útil) entra nos erros, com a mensagem `B3 sem arquivo de <dataset> desde <data>`, log em ERROR e o erro no `--summary-json`. A conta usa só os arquivos já gravados e os `400` da rodada, sem rede nem arquivo de estado; arquivos baixados na mesma rodada limpam a sequência.
- **O alarme também roda no modo de plano.** O `check` devolvia o `400` como `skip-unavailable` e o `sync --from-plan` só baixa itens `download`, então o alarme nunca disparava. Agora o `check` faz a mesma conta sobre o plano (dias do plano com `download` ou em dia contam como tendo arquivo) e, quando o dataset fecha o limite, devolve os itens com `400` como `download` (motivo `b3-400-dias-uteis-seguidos`): o `sync --from-plan` tenta, recebe o `400` e acusa o erro.
- **Arquivo só com o manifesto lateral conta como existente.** Depois do envio o CSV sai da pasta e fica só `<nome>.csv.manifest.json`; a conta de dias sem arquivo passa a ler também esses manifestos.
- **Um `400` não conta como arquivo baixado.** O resumo do `sync` (`baixados/total` e `--summary-json`) deixa de contar como baixadas as datas que a B3 respondeu com `400`. Com isso o código de saída é coerente: uma rodada em que todas as datas dão `400` e o dataset estoura o limite sai com **1** (nada baixou, há erro); se algo baixou na mesma rodada sai com 3; feriado isolado sai com 0.

## [0.5.3] - 2026-11-25

### Corrigido

- **O conversor lê só a versão vigente de cada bruto.** O bruto guarda cada versão carimbada (`cotacaohistorica_2026@AAAAMMDD.zip`, 14 versões de ~90 MB no caso real) e todas viram o mesmo Parquet; o `convert` as lia todas, em ordem de nome, e o resultado só saía certo porque a mais nova era gravada por último, a cada rodada. Agora escolhe a vigente por `quantilica.core.lake.select_current` antes de converter: as anteriores não são lidas (contam em `skipped`, salvo os COTAHIST diários e mensais superados pelo anual, que o `convert` ignora sem contar), a segunda rodada não reconverte nada e uma versão nova converte só ela, substituindo o Parquet anterior sem duplicar linhas. O `inventory()` marca as versões anteriores como `superado`. O carimbo do anual que decide se um diário ou mensal está contido nele passa a ser o da versão vigente (antes, um anual sem carimbo valia `99999999` mesmo havendo outro carimbado, e o `lake build` e o `convert` podiam divergir).

## [0.5.2] - 2026-11-24

### Corrigido

- **Inventário do conversor não cai mais com os COTAHIST diários e mensais.** Os arquivos das pastas `cotacaohistorica-diario` e `cotacaohistorica-mensal` (coleta antiga, 2014 a abril de 2023) recebiam o motivo `dataset_desconhecido`, que não é um motivo válido de `Planned`: o `inventory()` lançava `ValueError` e a auditoria do lake, sem inventário, cobrava Parquet de cada um (`sem_parquet`). Cada registro deles já está no COTAHIST anual do mesmo ano, que é o que vira Parquet (converter os dois duplicaria linhas no `ano=`). Agora o inventário os marca como `superado`, **só quando o anual daquele ano existe no bruto** com carimbo igual ou posterior ao dia (no mensal, ao fim do mês menos 4 dias: o último pregão pode cair antes do fim do mês); sem ele, o diário ou mensal é a única cópia dos dados e segue esperando Parquet. O `convert` ignora os superados sem contar erro. Um arquivo cujo dataset não se reconhece segue esperando Parquet (a auditoria o acusa).
- **Resposta vazia da B3 em `indices_carteiras` vira Parquet vazio.** Quando o `GetPortfolioDay` responde 200 com `header` e `results` nulos (a B3 não tem carteira para a data), o conversor lançava `JSON sem header/results` e a tarefa do dataset inteiro falhava. Agora grava um Parquet vazio, com o esquema da carteira (`data_carteira`, `redutor` e `qtd_teorica_total` nulos), na partição que vem do nome do arquivo; a auditoria o cobre sem exceção. JSON sem a estrutura esperada continua sendo erro.

## [0.5.1] - 2026-11-19

### Adicionado

- Testes: identidade do registro conferida.

### Alterado

- A leitura do `DerivativesOpenPosition` (`read_derivativos_agro`) usa `quantilica.analytics.reader.read_csv_resilient` em vez de `pl.read_csv`. A saída não muda (teste contra um golden da leitura anterior); um arquivo em cp1252/latin-1 passa a ser lido, com aviso no log, em vez de falhar.
- Requer `quantilica-analytics>=0.15.0` (antes `>=0.5.0`): o `read_csv_resilient` sem recuo silencioso de encoding vem da 0.10.0, e a conferência de saídas completas (`LakeWriter.origin_complete`), da 0.15.0.
- CI e infraestrutura alinhados ao template (fetcher-template v0.2.1).

### Corrigido

- `lake`: o build sem mudança não lê mais o bruto. Antes de ler o COTAHIST, o CSV de derivativos ou o JSON de índice, confere no rodapé do Parquet se o arquivo já está em dia e, estando, só conta `skipped`. Nos derivativos, em que o contrato só sai das linhas, as pastas `contrato=` do dia são listadas no lake. Mesma contagem de `converted`/`skipped`/`errors`; `force` e bruto novo seguem convertendo.
- `lake`: os derivativos só são dados por completos (pulo sem ler o arquivo) quando todos os contratos do arquivo, declarados ao lake antes da primeira gravação (`origin_outputs`), existem com o sha256 atual (`LakeWriter.origin_complete`) e a partição do dia é a do nome. Uma conversão que parou no meio (falha no contrato k) deixa de virar pulo permanente: o arquivo é relido e só os contratos que faltam são gravados. Lake gravado sem a declaração reconverte uma vez. Exige `quantilica-analytics>=0.15.0`.
- CI: o pyproject declara o PyPI antes do índice Quantilica (`[[tool.uv.index]]`), e o workflow perde `--index` e `--index-strategy`. Com a estratégia padrão `first-index`, o `uv sync` só consulta o índice para o que não está no PyPI (`quantilica-analytics`) e deixa de receber o 503 intermitente que o GitHub Pages devolve a caminhos inexistentes.

## [0.5.0] - 2026-11-14

### Adicionado
- Documentação dos dados em `docs/`, conforme a norma de documentação dos dados: página, dicionário de todas as variáveis e esquema de referência para cada um dos três datasets (`cotacaohistorica`, `derivativos_agro` e `indices_carteiras`). Um teste a verifica.
- O fetcher declara os fatos da fonte (`FetcherInfo`: id canônico, apelidos, órgão, licença, página e cadência) para o registro de fetchers da Quantilica.

### Alterado
- A fonte é declarada como de redistribuição restrita no registro de fetchers (`redistribuicao="restrita"`): os termos de uso da B3 vedam a coleta automatizada e não há licença aberta. Os dados ficam para uso interno.
- Requer `quantilica-core>=0.20.0` (e `quantilica-cli>=0.18.0` como host).

## [0.4.1] - 2026-11-05

### Corrigido
- `convert` sem o extra `analysis` falha com a instrução de instalação (`quantilica install b3 --extra analysis`) em vez de um erro de import genérico, e o `sync` passa a ter diretório de saída padrão fixo.

## [0.4.0] - 2026-11-04

### Adicionado
- Coleta de `derivativos_agro` e `indices_carteiras` (TC-01). `derivativos_agro` baixa o
  `DerivativesOpenPosition` pelo protocolo A4 de duas etapas (`requestname` -> token ->
  `download/?token=`; `400` vira "sem arquivo" e é ignorado sem erro), uma entrada por dia
  útil da janela (`B3_LOOKBACK_DAYS`, padrão 5). `indices_carteiras` lê o `GetPortfolioDay`
  de IBOV, IBRX100 (código `IBXX` na API), SMLL, IDIV, IFIX e IFIL; o endpoint só serve a
  carteira vigente e o arquivo leva a data do cabeçalho da resposta.
- Lake: `derivativos_agro` com partições `ano/mes/dia/contrato` (segmento `AGRIBUSINESS`,
  um Parquet por ativo-objeto: BGI, CCM, ICF, SJC, ETH, CNL...) e `indices_carteiras` com
  `indice/ano/mes/dia`, pesos como decimal e quantidade teórica inteira.
- `B3FetcherApp`: `check` informa `skip-unavailable` para data sem arquivo.

### Removido
- Grupo `btc_posicoes_abertas` (e o dataset do Lake): não tinha URL e a sondagem de
  2026-11-03 não achou `fileName` do `requestname` para o empréstimo de ativos. Não há
  stub; reabrir quando houver fonte (nota de sondagem no repositório `planning`).

### Alterado


## [0.3.0] - 2026-11-04

### Corrigido
- Política de frescor volta a F2 (`HEAD_FALLBACK_GET`): `REMOTE_ONLY` (F3, para fontes sem validadores) causava re-download diário de fontes com Last-Modified/ETag, porque descartava o Last-Modified e o nome do arquivo caía em `@hoje`.

### Alterado
- Exige `quantilica-core>=0.16.0`.

## [0.2.1] - 2026-10-29

### Corrigido

- `read_records` lê como UTF-8 o registro que vem nessa codificação num arquivo Latin-1
  (`FROTA OCEÂNI`, em 2026). Lido como Latin-1, ele ficava com um caractere a mais e
  deslocava os campos seguintes; o vencimento `09999123` impedia a conversão do ano.

## [0.2.0] - 2026-10-27

### Adicionado

- `lake`: suporte à conversão para o Parquet Lake Hive padronizado do ecossistema
  (`cotahist/ano=<ano>/<file_key>.parquet`), gerando `_dataset.json` com metadados
  e schema auditáveis.
- Entry point `quantilica.lake` registrando `b3 = "b3_fetcher.lake:converter"`
  para orquestração unificada de conversão via CLI (`quantilica lake convert`)
  e workers.
- Comandos `convert` e `pipeline` integrados ao `FetcherApp` com suporte a
  `--lake`, `--dataset` e `--force`.
- Dependência `quantilica-core` atualizada para `>=0.13.0` e, no extra `analysis`, `quantilica-analytics` para `>=0.5.0`: são as primeiras versões com o contrato e o escritor do lake.

## [0.1.0] - 2026-10-20

### Corrigido

_(antes da primeira publicação)_

- `reader`: campos com vírgula implícita (preços, volume, `preco_exercicio_pontos`)
  passam a `Decimal` exato, com precisão igual ao tamanho do campo e escala tirada
  do próprio layout (`(11)V99` em 13 posições → 2 casas; `(07)V06` → 6). Antes a
  divisão era feita em `Float64`: R$ 37,80 saía como `37.800000000000004`.
- `reader`: conversões estritas. Campo em branco vira nulo; qualquer outro valor que
  não caiba no tipo do layout (número, data) levanta erro em vez de virar nulo.
- Conferido em 2026-10-20 com os 40 arquivos anuais de 1986 a 2025: nenhum erro nem
  nulo; nos 9.834 pregões em comum com uma carga anterior de referência, 9.832 têm
  contagem, soma do último preço e soma do volume idênticas.

### Adicionado

- Coletor das Cotações Históricas (COTAHIST) da B3: download dos arquivos
  anuais `COTAHIST_A<ano>.zip` (série desde 1986) via `FetcherApp` (`sync`,
  `check`, `list`), com manifest SHA-256 e escrita atômica.
- `reader` opcional (extra `analysis`) que parseia o TXT posicional de 245
  bytes (registros `00`/`01`/`99`) para Polars, com tabelas auxiliares
  (BDI, especificação, índice de correção, tipo de mercado).
- CLI standalone e plugin Typer para o `quantilica-cli` (`quantilica b3`).
