# Remoção de silêncio em gravações de fala

O projeto compara Peak Thresholding e Short-Time Energy (STE) em 49 gravações do C-ORAL-BRASIL II. Cada gravação passa pelos dois métodos na sua taxa de amostragem original. O repositório inclui as tabelas e as figuras. A execução local gera os quatro WAVs de cada faixa em [resultados](resultados/).

Trabalho desenvolvido no ICMC-USP por Isaque Gabriel Santos Queiroz Matos, Matheus Alves Oliveira e Leonardo Pedroso Mendes.

## Obtenção da base

Baixe o conjunto `MEDIA_PUBLISHED` pela [página oficial do C-ORAL-BRASIL II](https://c-oral-brasil.org/c-oral-brasil-ii.php). Extraia as pastas das gravações em `dados/MEDIA_PUBLISHED/`, mantendo a estrutura do arquivo original. Um exemplo de caminho é `dados/MEDIA_PUBLISHED/bmedin02/bmedin02.wav`. Confira se há 49 WAVs antes de executar o processamento.

Raso, T., Mello, H., Ferrari, L. A. e Rocha, B. (2026). *C-ORAL-BRASIL II: corpus de referência do português brasileiro falado formal, mídia e telefone*. [DOI](https://doi.org/10.17605/OSF.IO/W94JT). O corpus é distribuído sob a licença [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).

## Configuração experimental

| Parâmetro | Valor |
|---|---:|
| Limiar Peak | −35 dBFS |
| Limiar STE | −45 dBFS |
| Janela de classificação | 20 ms |
| Duração mínima de silêncio consecutivo | 200 ms |
| Margem preservada em cada ponta | 40 ms |
| Crossfade linear por junção | 5 ms |

O processamento começa subtraindo a média da gravação inteira para remover o DC offset. O Peak preserva uma janela quando o maior valor absoluto é pelo menos 10^(−35/20). O STE preserva a janela quando a soma dos quadrados das amostras é pelo menos N × 10^(−45/10), sendo N o número real de amostras da janela. A última janela participa mesmo quando é parcial.

O algoritmo mede a duração de cada sequência de janelas silenciosas. Sequências com pelo menos 200 ms mantêm 40 ms de cada lado, e somente o interior entra no WAV de descartes. Um silêncio de exatamente 200 ms gera, portanto, um descarte de 120 ms. Na junção, as últimas amostras à esquerda e as primeiras à direita se sobrepõem por 5 ms, com pesos lineares complementares de 1 a 0 e de 0 a 1. Cada junção encurta a saída pelo comprimento dessa sobreposição. As durações são discretizadas na taxa da faixa.

## Resultados

As 49 gravações somam 16.960,713 s. Os percentuais abaixo usam a duração total do corpus como denominador.

| Método | Cortes | Tempo descartado (s) | Tempo sobreposto (s) | Duração final (s) | Redução da duração |
|---|---:|---:|---:|---:|---:|
| Peak | 3.100 | 1.051,266 | 15,474 | 15.893,972 | 6,29% |
| STE | 2.882 | 998,266 | 14,386 | 15.948,061 | 5,97% |

- Em cada pasta de faixa, os arquivos com sufixo `_processado.wav` contêm a edição final. Os arquivos `_removido.wav` contêm os interiores descartados em ordem temporal. A figura `detalhe_cortes.png` destaca esses interiores sobre o WAV original.
- O [CSV de cortes](resultados/janelas_removidas.csv) registra um intervalo contínuo por linha em coordenadas da gravação original, com início inclusivo e fim exclusivo. O [CSV de métricas](resultados/metricas.csv) distingue as amostras descartadas das sobrepostas. A contagem satisfaz `originais = finais + removidas + sobrepostas`.
- A [tabela global](resultados/global.csv) apresenta a redução ponderada por amostras e por duração. Elas podem diferir porque o corpus inclui várias taxas de amostragem. Em [pares.csv](resultados/pares.csv), cada linha compara a mesma gravação, com diferença em pontos percentuais calculada como STE menos Peak.
- O tempo de classificação é a mediana de três execuções por método e gravação.

## Figuras do artigo

As figuras foram elaboradas em Python com a biblioteca Matplotlib. Uma [versão anterior de visualizacao.py](https://github.com/isaquematosq/estudo-comparativo-vad/blob/4d0ba3df32212f4f449e2f986b39a2b1dd20935e/scripts/visualizacao.py) gerou os cinco arquivos de [graficos/](graficos/).

| Arquivo | Conteúdo |
|---|---|
| `boxplot_reducao.png` | Distribuição das reduções percentuais nas 49 gravações. |
| `tempos.png` | Distribuição dos tempos de classificação por método. |
| `pares.png` | Comparação das reduções de Peak e STE em cada gravação. |
| `formas_de_onda.png` | Formas de onda completas de `bmedin02`, original e processada por cada método. |
| `janelas_removidas.png` | Cópia do detalhe dos cortes de `bmedin02`. |

Após a elaboração das figuras, o [script de visualização](scripts/visualizacao.py) foi simplificado. A versão atual gera apenas `resultados/<faixa>/detalhe_cortes.png` para cada uma das 49 gravações. Os dois painéis mostram os mesmos 2 segundos do sinal original. As cores destacam os intervalos descartados e o percentual de cada título indica a redução da duração da gravação inteira, incluindo o efeito do *crossfade*.

## Como executar no Windows

Na primeira execução em outra máquina, abra o PowerShell na raiz do projeto e prepare o ambiente.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Execute os scripts em ordem para gerar os WAVs e os intervalos, calcular as estatísticas e desenhar o detalhe dos cortes.

```powershell
.\.venv\Scripts\python.exe scripts\processamento.py
.\.venv\Scripts\python.exe scripts\analise.py
.\.venv\Scripts\python.exe scripts\visualizacao.py
```

A execução substitui os resultados locais. Os tempos de classificação podem variar entre execuções e máquinas. O [notebook de validação](validacao_matematica.ipynb) usa exemplos sintéticos e pode ser executado sem baixar o corpus.
