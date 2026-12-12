<h1 align="center">
<picture><source media="(prefers-color-scheme: dark)" srcset="web/public/brand/astas/astas-horizontal-solid-on-dark.svg"><img src="web/public/brand/astas/astas-horizontal-solid-on-light.svg" alt="ASTAS" width="300"></picture>
</h1>

<p align="center"><b>AI-Driven Scientific Trend Analysis System</b><br>Mapeia os tópicos de pesquisa das teses e dissertações de um programa de pós-graduação<br>e os compara com a literatura mundial no OpenAlex.</p>

<p align="center"><a href="#início-rápido">Início rápido</a>&emsp;<a href="docs/method.pt-BR.md">Método</a>&emsp;<a href="#documentação">Documentação</a>&emsp;<a href="README.md">English</a></p>

<p align="center"><img src="docs/images/demo.gif" alt="Um passeio pelo painel: o início do programa, o mapa de tópicos, um tópico, o programa no mundo e o tema escuro" width="100%"></p>

O ASTAS foi construído no Programa de Pós-Graduação em Nanociências (PPGNano) da Universidade Franciscana (UFN), sobre
os 244 trabalhos do seu repositório. As imagens estão em inglês, com os números da versão publicada em
9 de dezembro de 2026.

## O que ele responde

<table>
<tr>
<td width="50%" valign="top">
<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/changes-dark.webp"><img src="docs/images/changes-light.webp" alt="Faixas que alargam ou estreitam com a parte de cada tópico nos trabalhos de três períodos"></picture>
<br><b>O que o programa pesquisa mais, e menos?</b><br>A parte de cada tópico nos trabalhos, período a período.
</td>
<td width="50%" valign="top">
<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/evolution-dark.webp"><img src="docs/images/evolution-light.webp" alt="Linhas do crescimento de um tópico: 6,1 vezes no programa, 33% no mundo, quase igual no Brasil"></picture>
<br><b>Um tópico acompanha o mundo?</b><br>O crescimento dele no programa, no mundo e no Brasil.
</td>
</tr>
<tr>
<td width="50%" valign="top">
<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/flow-dark.webp"><img src="docs/images/flow-light.webp" alt="Fluxo do nanossistema principal de 32 trabalhos até a aplicação principal"></picture>
<br><b>Do que tratam os trabalhos?</b><br>Do nanossistema principal até a aplicação.
</td>
<td width="50%" valign="top">
<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/world-dark.webp"><img src="docs/images/world-light.webp" alt="O horizonte da Terra com 7 tópicos que só crescem no mundo, 4 que crescem aqui e no mundo e 1 que não cresce em nenhum"></picture>
<br><b>O que cresce aqui e lá fora?</b><br>Os tópicos no horizonte, conforme o movimento de cada um.
</td>
</tr>
</table>

<p align="center"><img src="docs/images/phones.webp" alt="Quatro telas do painel no celular, nos temas claro e escuro" width="100%"></p>

<p align="center">Feito também para o celular, em português e inglês, claro e escuro.</p>

## O que faz

```mermaid
flowchart LR
    A[Coleta<br/>TEDE, OAI-PMH] --> B[Limpeza<br/>pessoas, duplicatas, anos, PDFs]
    B --> C[Leitura dos PDFs<br/>resumo, introdução, conclusão]
    C --> D[Perfil<br/>um LLM escreve o tema de cada trabalho]
    D --> E[Tópicos<br/>BERTopic, K por uma regra fixa]
    E --> F[Rótulos e checagens<br/>rótulos, reatribuição, facetas]
    C --> G[OpenAlex<br/>tópicos, séries mundiais, ODS, literatura relacionada]
    E --> G
    F --> H[Publicação<br/>uma versão fixa]
    G --> H
    H --> I[Painel público]
```

- **Painel público** (`/dashboard/<programa>`), em português e inglês, sem login e sem rastreamento: os tópicos do
  programa com tamanho e tendência, os trabalhos com busca e filtros, os trabalhos semelhantes e a literatura mundial
  relacionada de cada um, as linhas de pesquisa, os Objetivos de Desenvolvimento Sustentável e como cada tópico se
  compara com o mundo e com o Brasil.
- **Admin** (`/admin`): roda a coleta, a limpeza e o processamento, revisa os registros duvidosos, edita rótulos,
  imprime relatórios e publica versões.
- **Tudo é calculado antes** e publicado como uma versão fixa; nenhum modelo roda enquanto uma página é servida.

O método de cada etapa, e o experimento que fez dele o padrão, está em [docs/method.pt-BR.md](docs/method.pt-BR.md).

## Início rápido

É preciso Docker com Compose. Numa máquina com GPU NVIDIA, também o NVIDIA Container Toolkit e o
[Ollama](https://ollama.com) com `qwen3:14b`; sem GPU, uma chave da API do DeepSeek (ou de outra) no lugar. A chave do
[OpenAlex](https://openalex.org) é grátis.

```sh
git clone https://github.com/luizbcardoso/astas.git && cd astas
cp .env.example .env      # defina POSTGRES_PASSWORD e as chaves; numa máquina só com CPU, veja abaixo
make up                   # banco, API, web e o worker
make openalex-sdgs        # o classificador de ODS
make openalex-classifier  # o classificador de tópicos do OpenAlex (só em máquinas com GPU)
```

Abra `http://localhost:8080/admin`, crie a conta com o código de configuração (`docker compose logs api` mostra),
ligue o programa em Programas e rode as tarefas na ordem ([docs/benchmark.md](docs/benchmark.md)).

**Numa máquina só com CPU**, no `.env`:

```sh
COMPOSE_PROFILES=cpu
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=...
OPENALEX_ROUTE=api
```

Nada mais muda; o [docs/cpu_gpu.md](docs/cpu_gpu.md) traz os detalhes e os tempos medidos em cada máquina.

## Tempo e custo

Uma execução completa nos 244 trabalhos, a partir de um banco vazio, medida em dezembro de 2026:

| | Máquina com GPU (RTX A4000) | Máquina só com CPU (i7-13700) |
|---|---|---|
| Tempo | cerca de 4 h 45 min, quase tudo no LLM local | cerca de 9 h 20 min antes das otimizações de CPU deste código, quase tudo nos codificadores |
| LLM | local, sem custo | DeepSeek, cerca de US$ 0,85 |
| OpenAlex | cerca de US$ 0,52 | cerca de US$ 0,83 (classificar todos os trabalhos pela API: US$ 2,44) |

Cada tarefa registra o seu tempo e o preço de cada chamada; `make report-run` monta a tabela
([docs/logs.md](docs/logs.md), [docs/costs.md](docs/costs.md)).

## Documentação

| Página | O quê |
|---|---|
| [method.pt-BR.md](docs/method.pt-BR.md) | Cada etapa, seus parâmetros e a evidência por trás de cada padrão ([English](docs/method.md)) |
| [architecture.md](docs/architecture.md) | Contêineres, código, dados, tarefas, privacidade |
| [configuration.md](docs/configuration.md) | Todas as variáveis; como trocar o modelo, o LLM, a máquina ou o endereço |
| [cpu_gpu.md](docs/cpu_gpu.md) | Instalação numa máquina com GPU ou só com CPU |
| [costs.md](docs/costs.md) | Preços e como estimar uma execução |
| [logs.md](docs/logs.md) | O que é registrado e a tabela de tempo e custo |
| [benchmark.md](docs/benchmark.md) | O protocolo de uma execução completa medida |
| [interface.md](docs/interface.md) | Regras e checagens do painel e do admin |

As páginas técnicas estão em inglês; o método e este README, nas duas línguas.

## Desenvolvimento

```sh
make ci     # lint, tipos e testes do Python; lint, tipos, testes unitários e ponta a ponta da web; auditorias; segredos
make hooks  # pre-commit: Ruff e gitleaks
```

Os testes rodam no Docker contra o PostgreSQL e não precisam de GPU. O workflow do GitHub roda `make ci` a cada push.

## Referências

O pipeline e a modelagem de tópicos estão descritos em:

- CARDOSO, L. B. *et al.* Automated extraction of a digital library to a structured database from a nanosciences
  graduate program. Preprint, 2026 (doi:[10.13140/RG.2.2.15334.59204](https://doi.org/10.13140/RG.2.2.15334.59204)).
- CARDOSO, L. B. *et al.* Automatic mapping of research lines on nanosciences literature with topic modeling, LLMs
  and the OpenAlex classifier. Preprint, 2026 (doi:[10.13140/RG.2.2.14836.59523](https://doi.org/10.13140/RG.2.2.14836.59523)).

## Créditos

- **[Universidade Franciscana (UFN)](https://www.ufn.edu.br)** e o seu Programa de Pós-Graduação em Nanociências,
  onde o ASTAS foi construído.
- **[IBICT](https://www.gov.br/ibict)**, pelo TEDE, o sistema de teses e dissertações cuja interface OAI-PMH é a fonte
  dos trabalhos.
- **[FUSE UI](https://fuseui.overclk.tech/)**, da **Overclock**, o design system da interface.
- **[OpenAlex](https://openalex.org)** (OurResearch), pela literatura mundial, pelo classificador de tópicos e pelo
  classificador de ODS, e o **Catálogo de Teses e Dissertações da CAPES**, pelas linhas de pesquisa.

Desenvolvido por Luiz Batista Cardoso.

## Licença

Código sob a [licença MIT](LICENSE). Issues são bem-vindas ([CONTRIBUTING.md](CONTRIBUTING.md)).
