# ASTAS

**AI-Driven Scientific Trend Analysis System.** O ASTAS mapeia os tópicos de pesquisa das teses e dissertações de um
programa de pós-graduação e os compara com a literatura mundial no OpenAlex. Foi construído no Programa de
Pós-Graduação em Nanociências (PPGNano) da Universidade Franciscana (UFN), sobre os 244 trabalhos do seu repositório.

Read in English: [README.md](README.md).

![Início do painel do PPGNano](docs/images/home-1280-light-pt-BR.png)

| Tópicos no mapa | Um tópico | Trabalhos, no celular | O programa no mundo |
|---|---|---|---|
| ![Mapa](docs/images/map-1280-dark-en.png) | ![Tópico](docs/images/topic-1280-light-pt-BR.png) | ![Trabalhos](docs/images/works-360-light-pt-BR.png) | ![Mundo](docs/images/world-1280-light-en.png) |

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
