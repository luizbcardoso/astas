# Método: o que cada etapa faz e por que é o padrão

Cada padrão abaixo foi escolhido por um experimento sobre as 244 teses e dissertações do Programa de Pós-Graduação em
Nanociências (PPGNano) da Universidade Franciscana, feito em dezembro de 2026 numa só máquina (Intel i7-13700, NVIDIA
RTX A4000 de 16 GB). Cada seção diz o que a etapa usa, o resultado que fez dela o padrão, como se compara com o estudo
de modelagem anterior (Cardoso et al., 2026b) e o que se pode mudar na configuração. Os números são os medidos; o
[benchmark.md](benchmark.md) descreve como medi-los de novo.

English version: [method.md](method.md).

## 1. Texto dos trabalhos

**Usa.** Os PDFs de cada trabalho são lidos página por página (PDFium, e o pypdf nas páginas que o PDFium devolve
quebradas); a versão final é escolhida pelo nome do arquivo e pela completude; resumo, abstract, introdução e
conclusão são recortados pelo sumário do PDF, pelo sumário impresso ou por padrões de título. O abstract em inglês vem
dos metadados ou do PDF.

**Por quê.** Nos 244 trabalhos, a introdução foi encontrada em 244 e a conclusão em 243 (a que falta é de uma versão
parcial), conferido com o texto que o próprio DSpace extrai de cada PDF e com a leitura de 30 trabalhos.

**Trabalhos só com versão parcial ficam fora das análises de texto.** Doze trabalhos têm só uma versão parcial no
TEDE (nove sob embargo até 2027–2028). A inclusão foi testada com critérios fixados antes de rodar: o perfil de um
falhou, a evidência da aplicação caiu para 64%, e a silhueta do modelo (0,052) e a concordância com o modelo sem eles
(ARI 0,802) ficaram abaixo da variação entre sementes. Eles continuam com os metadados em todas as contagens.

## 2. Embeddings

**Usa.** BGE-M3 (Chen et al., 2024) para título, abstract e palavras-chave em inglês e para os perfis; SPECTER2
(Singh et al., 2023) no abstract em inglês, como o espaço em que se mede a separação dos tópicos (silhueta);
multilingual-e5-large-instruct (Wang et al., 2024) com uma instrução que pede o tema de pesquisa. Cada modelo é fixado
numa revisão. Na GPU os codificadores rodam em meia precisão; na CPU, em precisão completa, que lá é 3,6 vezes mais
rápida (64 textos: 174 s contra 49 s).

## 3. Perfil do tema de pesquisa por um LLM

**Usa.** Numa chamada, o LLM lê título, palavras-chave, abstract, resumo, introdução e conclusão (cerca de 4.400
tokens por trabalho, no máximo 10.400) e escreve, em JSON: o problema de pesquisa, o nanossistema principal (10
classes) e a aplicação principal (12 classes), os métodos usados (8 marcações), os principais resultados e
palavras-chave, cada campo depois de uma citação copiada do texto. Um campo cuja citação não está no trabalho fica fora
do texto que os modelos de tópicos leem. Modelo padrão: Qwen3-14B no Ollama, raciocínio ligado, temperatura 0.

**Por que estes parâmetros.** Numa amostra de 20 trabalhos estratificada por nível e período, três ajustes foram
comparados com um modelo de referência maior, com critérios fixados antes de rodar:

| Ajuste | JSON válido | Evidência encontrada | Kappa nanossistema / aplicação com a referência |
|---|---|---|---|
| Raciocínio desligado, temperatura 0 | 100% | 93,0% | 0,93 / 0,75 |
| **Raciocínio ligado, temperatura 0** | 100% | **94,0%** | **1,00 / 1,00** |
| Raciocínio ligado, temperatura 0,5–0,7 | 100% | 92,7–94,0% | 0,87–1,00 / 0,83–0,91 |

**Por que este contexto.** Quatro formas de entregar o trabalho ao modelo foram comparadas na mesma amostra:

| Contexto | Evidência encontrada | Kappa com a referência | Segundos por trabalho |
|---|---|---|---|
| **Resumo, abstract, introdução e conclusão numa chamada** | **95,0%** | **1,00 / 1,00** | **31** |
| Uma chamada por seção, depois uma fusão | 72,6% | 1,00 / 0,90 | 229 |
| Trechos recuperados por campo | 93,0% | 0,87 / 0,91 | 33 |
| Corpo cortado numa janela de 32K | 90,0% | 1,00 / 0,73 | 51 |

**Um modelo local de 14B basta?** Nos 232 trabalhos, contra o DeepSeek V4.1 Flash (um modelo muito maior, mesmo
prompt): o mesmo nanossistema em 87,1% e a mesma aplicação em 85,8% dos trabalhos, kappa 0,851 e 0,822, no nível que
dois modelos alcançaram no estudo anterior (0,853 e 0,730). Por isso o modelo local é o padrão, e a execução inteira
pode ser repetida numa só máquina; `LLM_PROVIDER=deepseek` ou `openai_compatible` passa o mesmo prompt por uma API
(numa máquina sem GPU, por exemplo). No teste em CPU com o DeepSeek como modelo principal, 228 de 232 perfis vieram
válidos; os outros 4 escreveram `summary` onde o esquema pede `value`, porque o modo JSON dessa API não impõe o
esquema. `LLM_FALLBACK` pergunta a um segundo provedor sempre que a resposta do principal falha na validação.

## 4. Modelo de tópicos e número de tópicos

**Padrão.** BERTopic (Grootendorst, 2022) sobre os perfis: vetores do e5 com instrução, UMAP (McInnes et al., 2018)
com 15 vizinhos, 5 dimensões e cosseno, depois k-means com 10 inícios; as 25 palavras de cada tópico vêm de um
vocabulário comum (lemas spaCy de substantivos, nomes próprios e adjetivos, em pelo menos 2 trabalhos e no máximo na
metade). K vai de 5 a 30 com sementes de 0 a 4; o ajuste escolhido é o de maior NPMI médio entre os que têm
diversidade de pelo menos 0,7 e pelo menos 5 tópicos efetivos, e a execução escolhida é a semente medoide (a que mais
concorda com as outras).

**A comparação.** 530 execuções: cinco métodos (NMF, LDA, BERTopic com k-means sobre BGE-M3, BERTopic com HDBSCAN,
BERTopic com k-means sobre e5), três textos (abstract em inglês, texto completo em português, perfil do LLM), todo o
intervalo de K e cinco sementes, cada uma com as mesmas medidas. O modelo do estudo anterior, NMF com K=10 sobre os
abstracts, foi antes reproduzido exatamente neste código (mesmas atribuições, AMI 1,000, e as 50 medidas iguais nas
cinco sementes), então é um ponto da mesma comparação. O ajuste que cada método recebe pela regra, média de cinco
sementes:

| Texto | Método | K | NPMI | C_V | Diversidade | Silhueta | AMI com orientadores | Estabilidade |
|---|---|---|---|---|---|---|---|---|
| Abstract | **NMF (estudo anterior)** | 10 | 0,126 | 0,678 | 0,868 | 0,058 | **0,351** | 1,000 |
| Texto completo | NMF | 30 | 0,115 | 0,744 | 0,831 | 0,022 | 0,282 | 0,768 |
| Perfil | **BERTopic k-means, e5** | 12 | 0,115 | 0,749 | 0,804 | **0,079** | 0,248 | **0,887** |
| Perfil | NMF | 20 | **0,191** | **0,812** | 0,740 | 0,022 | 0,277 | 0,821 |
| Perfil | BERTopic HDBSCAN | mín. 4 | 0,123 | 0,717 | 0,832 | 0,042 | 0,254 | 0,724 |
| Perfil | BERTopic k-means, BGE-M3 | 20 | 0,130 | 0,712 | 0,722 | 0,016 | 0,301 | 0,747 |
| Perfil | LDA | 8 | 0,032 | 0,619 | 0,734 | 0,002 | 0,195 | 0,191 |

A coerência (NPMI, C_V) não se compara entre textos: o perfil tem um vocabulário de 722 tokens e repete os nomes das
classes, o que faz as palavras coocorrerem por construção.

**A favor do padrão.**
- Uma checagem independente: cada trabalho é reatribuído pelo LLM a partir dos rótulos dos tópicos (seção 5). Com o
  modelo padrão, 0,81 dos trabalhos voltam ao próprio tópico (kappa 0,79); com o NMF K=10 do estudo anterior, 0,62
  (kappa 0,58) com os rótulos do LLM e 0,67 com os rótulos de um modelo maior.
- A maior estabilidade entre sementes no perfil (0,887) e uma silhueta maior (0,079 contra 0,058).
- A melhor posição média no perfil considerando todas as medidas, mas por pouco (2,39 contra 2,44 do NMF com K=20).

**Contra, e mantido à vista.**
- Pela regra da coerência sozinha, o NMF vence em todos os textos, inclusive no perfil (NPMI 0,191 contra 0,115).
- A concordância com os orientadores é menor (AMI 0,248 contra 0,351 do NMF sobre abstracts).
- No teste em CPU, com perfis escritos pelo DeepSeek em vez do Qwen, o BERTopic com BGE-M3 e o BERTopic com HDBSCAN
  empataram em primeiro pela posição média (2,44), e a variante com e5 ficou em terceiro (2,61); a reatribuição caiu
  para 0,68 (kappa 0,65).

**Como mudar.** `TOPIC_TEXT` (`profile` ou `abstract`), `TOPIC_METHOD` (`bertopic`, `nmf`, `lda`),
`TOPIC_CLUSTERING` (`kmeans`, `hdbscan`) e `TOPIC_EMBEDDING` (`e5-instruct`, `bge-m3`); o job `topics` aceita os
mesmos nomes como parâmetros para uma execução. NMF sobre os abstracts reproduz o estudo anterior.

## 5. Rótulos e a checagem por reatribuição

**Rótulos.** Os códigos dos tópicos seguem o tamanho (T01 o maior). O LLM lê as 10 palavras principais e os títulos
dos 15 trabalhos mais próximos do centro do tópico e escreve um rótulo em português e em inglês, com só a primeira
letra maiúscula e no máximo 8 palavras; um rótulo fora dessas regras é pedido de novo com outra semente, até três
vezes. Qualquer rótulo pode ser editado; o texto do LLM fica guardado ao lado, e o painel marca os rótulos do LLM como
gerados por IA.

**Reatribuição.** O LLM lê o título e o abstract de cada trabalho e os rótulos numerados do modelo e escolhe um.
Acerto, kappa de Cohen, AMI e a cobertura de cada tópico medem se os rótulos descrevem seus tópicos. No modelo do
estudo anterior, dois avaliadores de tamanhos diferentes concordaram entre si (kappa de 0,81 a 0,83), então a medida
reflete mais os rótulos do que o avaliador.

## 6. Facetas

O nanossistema, a aplicação e os métodos de cada trabalho são lidos do seu perfil, cada um com a sua citação. Contra o
DeepSeek nos 232 trabalhos: kappa 0,851 (nanossistema) e 0,822 (aplicação). As facetas acrescentam um eixo que os
tópicos não dão: a AMI delas com os tópicos é 0,43 e 0,30 no modelo do estudo anterior. Os métodos são a faceta mais
fraca (kappa por método de 0,22, análise de dados, a 0,88, in vivo).

## 7. Linhas de pesquisa

A linha de cada trabalho é a que o Catálogo de Teses e Dissertações da CAPES registra. Para trabalhos que o catálogo
ainda não lista (de 2025 em diante) ou marca como "NÃO INFORMADO", o LLM escolhe uma linha, ou nenhuma, sem ver o
catálogo, o orientador nem o tópico. Contra o catálogo nos 244 trabalhos, com critérios fixados antes:

| Método | Acerto | Kappa |
|---|---|---|
| **LLM** | **0,829** | **0,584** |
| Similaridade e5 entre o trabalho e o nome da linha | 0,796 | 0,349 |
| Sempre a linha mais comum | 0,727 | 0 |

Só o LLM passou do limite fixado (kappa ≥ 0,40); o painel mostra quais linhas vieram dele.

## 8. Tópicos do OpenAlex

**Usa.** O classificador de tópicos v2 do OpenAlex (Qwen3-8B com uma camada linear sobre 4.516 tópicos), rodado
localmente em 8 bits numa GPU (cerca de 9 GB), ou a API do OpenAlex (`OPENALEX_ROUTE=api`, US$ 0,01 por trabalho).

**Por quê.** Três execuções locais deram o mesmo tópico principal para todos os trabalhos; o tópico principal local é
igual ao que a API serve em 97,5% dos trabalhos (238 de 244), e o da API está entre os três primeiros locais em todos
os 244.

## 9. Objetivos de Desenvolvimento Sustentável

O classificador de ODS v1.0.0 do OpenAlex roda localmente: um vetor Qwen3-Embedding-0.6B do título e do abstract
passa pela camada calibrada da versão publicada. No conjunto de teste do próprio classificador, os vetores calculados
aqui chegam a F1 0,694 contra 0,704 com os vetores que o OpenAlex serve (publicado: 0,702). Três execuções na GPU,
cada uma num processo, deram escores idênticos; o painel mostra os ODS com escore de pelo menos 0,5.

## 10. Literatura mundial relacionada

Para cada tópico e cada trabalho, os candidatos vêm de três fontes do OpenAlex (a pegada do tópico, a busca por
palavras e a busca semântica; artigos e revisões de 2008–2025 com abstract) e são pontuados por 0,5·cosseno (BGE-M3)
+ 0,3·BM25 (Robertson e Zaragoza, 2009) + 0,2·tópicos do OpenAlex em comum. Em 22 consultas separadas do ajuste,
julgadas às cegas: precisão nos 10 primeiros de 0,955 para esta pontuação, 0,936 para o cosseno sozinho, 0,895 para a
busca semântica do OpenAlex e 0,864 para o BM25 sozinho (a pontuação é significativamente melhor que o BM25,
p = 0,011).

`LITERATURE_MAX_TOKENS` (padrão 512) define quanto de cada artigo o BGE-M3 lê; 256 corta pela metade o tempo de
codificação na CPU e muda um pouco a ordem.

## 11. CPU ou GPU

O mesmo código roda nas duas; o `.env` decide ([cpu_gpu.md](cpu_gpu.md)). Os codificadores são as etapas que mais
precisam de GPU: no teste em CPU, os embeddings levaram 30 min contra 1 min, e a literatura relacionada 260 min
contra 25 min. As etapas de LLM por API ficam mais rápidas numa máquina sem GPU do que o modelo local na GPU, e passam
a custar dinheiro ([costs.md](costs.md)).

## Referências

As mesmas da [versão em inglês](method.md#references).
