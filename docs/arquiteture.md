# Arquitetura técnica do SITE_MUSHOKO

**Base examinada** · `ca1c3fa`, 28/12/2026.

[Regras](rule.md) · [Memória](memory.md) · [PRD](PRD.md) · [Design](design.md) · [Tarefas](task.md) · [Operação local](mvp.md)

## Visão geral

```mermaid
flowchart LR
    N["Navegador: HTML, CSS e JavaScript"]
    U["Operador: interface Mailpit"]
    subgraph C["Docker Compose: rede bridge backend"]
        S["site: Uvicorn e FastAPI"]
        M["mysql: contas, sessões, ficha e foto"]
        D["mongo: catálogo pt-BR"]
        E["mailpit: caixa de teste"]
        V1[("mysql_data")]
        V2[("mongo_data")]
        F["Arquivos estáticos da imagem do site"]
        S -->|"MySQL / 3306"| M
        S -->|"MongoDB / 27017"| D
        S -->|"SMTP / 1025"| E
        S --> F
        M --- V1
        D --- V2
    end
    N -->|"127.0.0.1:8080 por padrão"| S
    U -->|"127.0.0.1:8025 por padrão"| E
```

O navegador fala HTTP com o FastAPI na mesma origem. O serviço `site`
entrega a interface e as APIs. MySQL e MongoDB compartilham a rede do
Compose e não publicam portas no host. O catálogo é conteúdo da
interface. O nome do jogador, a ficha e a imagem pertencem à conta.

## Stack verificada

| Camada | Tecnologias e versão |
| --- | --- |
| Interface | HTML, SVG, CSS e JavaScript nativos. Fetch, DOM, Web Storage, Web Animations, ResizeObserver e elementos de áudio/vídeo. |
| API | Imagem `python:3.13-slim-bookworm`, FastAPI `0.143.0`, Uvicorn `0.54.0`. Na prévia consultada, Python `3.13.18`, Pydantic `2.14.4` e Starlette `1.11.2`. Os dois últimos são transitivos. |
| Persistência e imagem | MySQL `8.4` e conector `8.4.0`. MongoDB `8.0` e PyMongo `4.15.5`. Argon2-cffi `23.1.0` e Pillow `12.2.0`. Na prévia foram observados MySQL `8.4.13` e MongoDB `8.0.40`. |
| E-mail | `smtplib` e `email` da biblioteca padrão Python. Compose usa `axllent/mailpit:v1.31.5`. |
| Compilação Rust | Imagem `rust:1.90-slim-bookworm`, edição Rust 2024, crate `rpg_core 0.1.0`, PyO3 `0.27.2` com `abi3-py311` e Maturin `1.10.2`. O build instala a wheel. O arquivo Rust está vazio e o fluxo HTTP não chama o módulo. |
| Validação | Alvo Docker `testes` usa `unittest` e declara `httpx 0.28.1` para desenvolvimento. `test_api.py` cobre acesso anônimo e erro do conector. O teste de duas contas exige MySQL descartável conforme [MVP](mvp.md). Os testes integrados do MVP foram executados no Chromium/Playwright, fora do repositório. |

## Estrutura e responsabilidades

```text
SITE_MUSHOKO/
├── AGENTS.md                  entrada para os documentos de orientação
├── README.md                  execução local
├── docs/                      regras, memória, PRD, arquitetura, design e tarefas
│   ├── animacao.md            geometria e verificação da arte
│   └── mvp.md                 operação, migração e edição do catálogo
├── Dockerfile                 compilação, alvo de testes e contêiner do site
├── docker-compose.yml          serviços, portas, rede, volumes e condições de saúde
├── .env.example               variáveis de exemplo
├── .dockerignore / .gitignore limites do contexto de build e do versionamento
├── init.sql                   estrutura inicial de users para um volume novo
├── images/                    ilustração do login e ícone
├── reference/                 materiais de referência, fora do build Docker
└── src/
    ├── APP/                   frontend estático servido pelo FastAPI
    │   └── midia/             clipe, trilha, panorama e som de lâmina
    └── CORE/
        ├── python/            API, operações sobre dados e migrações
        │   └── tests/         ponto de entrada da suíte Python
        └── rust/              crate experimental e manifestos da wheel
```

| Arquivos | Responsabilidades e comunicação |
| --- | --- |
| [index.html](../src/APP/index.html), [style.css](../src/APP/style.css) | Entrada, arte, formulários de conta, diálogo de transição e elementos de áudio. O CSS define pergaminho, acessibilidade visual e estados de transição. |
| [front.js](../src/APP/front.js), [contas.js](../src/APP/contas.js) | `front.js` envia login e sustenta as órbitas e luzes. `contas.js` gerencia os modais e chamadas de cadastro e recuperação. |
| [textos.js](../src/APP/textos.js), [pt-BR.json](../src/APP/pt-BR.json) | Carregam API, JSON inicial e último catálogo salvo, nessa ordem de prioridade. Preenchem textos e atributos marcados e fornecem `texto()` aos outros scripts. O backend também lê o JSON na carga inicial. |
| [transicao.js](../src/APP/transicao.js) | Prepara panorama, consulta a ficha e coordena clipe, saída de áudio, revelação e abertura do painel. Retorno da ficha usa `?mesa=1` e consulta autenticada. |
| [painel.js](../src/APP/painel.js), [painel.css](../src/APP/painel.css) | Criam a mesa no documento de entrada, com nome, nível, miniatura, áudio, saída e cards. A ficha abre outra página. Os outros cards abrem diálogos descritivos. |
| [ficha.html](../src/APP/ficha.html), [ficha.js](../src/APP/ficha.js), [ficha.css](../src/APP/ficha.css) | Página própria com edição, salvamento, foto e retorno à mesa. |
| [ficha-campos.json](../src/APP/ficha-campos.json), [foto.js](../src/APP/foto.js) | O JSON define grupos e tipos lidos no navegador e no servidor. O módulo de foto envia o corpo do arquivo e solicita a imagem separadamente. |
| [main.py](../src/CORE/python/main.py), [db.py](../src/CORE/python/db.py) | `main.py` monta estáticos, rotas, validação e ciclo de vida. `db.py` abre conexões MySQL e implementa tabela base, cadastro e verificação Argon2id. |
| [sessao.py](../src/CORE/python/sessao.py), [recuperacao.py](../src/CORE/python/recuperacao.py) | Sessão opaca, autorização por conta e logout. Recuperação implementa envio SMTP, limites, expiração, atualização de senha e revogação das sessões da conta. |
| [ficha.py](../src/CORE/python/ficha.py), [foto.py](../src/CORE/python/foto.py) | Ficha valida pelo esquema compartilhado e grava nome e dados em transação. Foto lê e grava a imagem validada com vínculo pela sessão. |
| [catalogo.py](../src/CORE/python/catalogo.py) | Mantém um cliente PyMongo por aplicação, inicializa `pt-BR`, incorpora chaves ausentes e lê o catálogo sob demanda. |
| [requirements.txt](../src/CORE/python/requirements.txt), [requirements-dev.txt](../src/CORE/python/requirements-dev.txt), [Cargo.toml](../src/CORE/rust/Cargo.toml), [pyproject.toml](../src/CORE/rust/pyproject.toml) | Declarações de dependências, versões e empacotamento. |

## Inicialização e carga de textos

```mermaid
flowchart TD
    A["Compose inicia MySQL, MongoDB e Mailpit"] --> B["MySQL e MongoDB passam nos testes de saúde"]
    B --> C["FastAPI inicia e verifica users"]
    C --> D["Migra nome, recuperação, sessões, fichas e fotos"]
    D --> E["Inicializa cliente MongoDB e catálogo"]
    E --> F["GET / redireciona para /src/APP/"]
    F --> G["textos.js lê cache e busca JSON inicial e API"]
    G --> H["Mescla JSON, cache e API, priorizando API"]
    H --> I["Aplica atributos e libera a interface"]
```

Valores existentes do MongoDB ganham prioridade no acréscimo de chaves
ausentes. O frontend usa o último catálogo salvo ou o JSON inicial
quando a consulta falha. O Compose aguarda os dois bancos na partida,
mesmo que o código trate a indisponibilidade posterior do catálogo.
O endpoint `/app/` indica que a API está respondendo e não verifica
cada dependência após a partida.

## Cadastro, login e recuperação

```mermaid
sequenceDiagram
    participant B as Navegador
    participant A as FastAPI
    participant M as MySQL
    B->>A: POST /app/register
    A->>M: Insere conta com hash Argon2id
    A-->>B: 201, ou erro de validação ou duplicidade
    B->>A: POST /app/login
    A->>M: Consulta a conta e verifica a senha
    alt Credenciais aceitas
        A->>M: Grava resumo da nova sessão
        A-->>B: 200 e cookie HttpOnly
        par Dados da mesa
            B->>A: GET /app/ficha
            A->>M: Resolve sessão e lê dados da conta
        and Transição
            Note over B: Prepara panorama, controla trilha e exibe clipe ou indicador estático
        end
    else Credenciais recusadas
        A-->>B: 401 e entrada permanece aberta
    end
```

```mermaid
sequenceDiagram
    participant B as Navegador
    participant A as FastAPI
    participant M as MySQL
    participant E as SMTP Mailpit
    B->>A: POST password-reset/request com e-mail e nome
    A-->>B: 202 genérico
    opt Conta compatível e emissão permitida
        A->>M: Registra resumo e expiração do código
        A->>E: Envia código em tarefa de fundo
    end
    B->>A: POST password-reset/verify com e-mail e código
    A->>M: Verifica prazo e tentativas, troca código por autorização
    A-->>B: reset_token ou 400
    B->>A: POST password-reset/confirm com token e nova senha
    A->>M: Consome autorização, troca hash e revoga sessões
    A-->>B: 204 ou 400
```

O cadastro devolve apenas `status`. O login devolve `status` e
`nome_personagem`. A API limita a senha de login a 128 caracteres,
marca respostas de `/app/` como privadas e sem armazenamento e trata
erros MySQL nas rotas com 503 genérico. A troca de senha consome a
autorização e revoga todas as sessões da conta na mesma transação.

O login usa uma sessão de oito horas em cookie `mushoko_sessao`,
`HttpOnly`, `SameSite=Strict`, caminho `/app`, com `Secure` conforme
o ambiente. O servidor guarda o resumo, nunca usa um ID informado pelo
cliente para autorizar ficha ou foto. Logout revoga a sessão atual. O
reset usa prazo de dez minutos para o código e dez minutos para a
autorização após verificação. Há intervalo mínimo de um minuto entre
emissões, limite de cinco erros no código e retenção de autorização ativa.

## MySQL e MongoDB

```mermaid
erDiagram
    USERS ||--o{ SESSOES_JOGADOR : autentica
    USERS ||--o| PASSWORD_RESETS : solicita
    USERS ||--o| FICHAS_PERSONAGEM : possui
    USERS ||--o| FOTOS_PERSONAGEM : possui
    USERS {
        int id PK
        varchar email UK
        varchar argon2_hash
        varchar nome_personagem
        timestamp created_at
        timestamp updated_at
    }
    SESSOES_JOGADOR {
        binary token PK
        int user_id FK
        datetime expira_em
    }
    PASSWORD_RESETS {
        int user_id PK, FK
        binary segredo UK
        boolean confirmado
        tinyint tentativas
        datetime solicitado_em
        datetime expira_em
    }
    FICHAS_PERSONAGEM {
        int user_id PK, FK
        json dados
    }
    FOTOS_PERSONAGEM {
        int user_id PK, FK
        mediumblob imagem
    }
```

As relações opcionais suportam contas antigas. As quatro tabelas filhas
usam exclusão em cascata se a conta for removida no banco. No MongoDB,
a coleção `catalogos` do banco padrão `mushoko` tem um documento
`{ "_id": "pt-BR", "idioma": "pt-BR", "textos": { "login.entrar": "Entrar" } }`
com chaves planas no campo `textos`. Na prévia, a consulta retornou 128
chaves e as cinco tabelas MySQL listadas acima. A coleção não tem relação
com usuários.

```mermaid
flowchart LR
    P["ficha.html e ficha.js"] -->|"GET ou PUT /app/ficha"| F["ficha.py"]
    P --> G["foto.js"]
    H["Mesa: painel.js"] --> G
    G -->|"GET ou PUT /app/foto"| A["foto.py"]
    F --> S["sessao.py: resolve cookie"]
    A --> S
    S --> R[("sessoes_jogador")]
    F --> B[("users e fichas_personagem")]
    F -->|"verifica existência da foto"| I[("fotos_personagem")]
    A -->|"valida, redimensiona e recodifica JPEG"| I
```

A ficha usa nome de `users`, os oito grupos em JSON e um indicador
`tem_foto`. Ela não transfere o BLOB. O nível é retornado como zero.
Maestrias iniciais usam `sem_rank`, PV/PM usam pares `0/0`, e os
outros campos começam vazios. A imagem é privada, com resposta
`no-store`. Aceita JPEG/PNG/WebP estáticos até 2 MiB, valida até
16 milhões de pixels de entrada e persiste JPEG de até 512 px por lado.

## Rotas e configuração

| Rota | Contrato principal |
| --- | --- |
| `GET /`, `GET /src/APP/`, `GET /images/…` | Redirecionamento 307, frontend e arquivos estáticos. `/src/APP/ficha.html` carrega a página que consulta a sessão pela API. |
| `GET /app/`, `GET /docs`, `GET /openapi.json` | Resposta de saúde da API e documentação padrão FastAPI. |
| `GET /app/textos` | `{idioma, textos}`, ou 503 se o catálogo estiver indisponível. |
| `POST /app/register` | E-mail, senha e nome opcional na API, exigido na interface. Resposta 201, 400 para duplicidade e 422 para entrada inválida. |
| `POST /app/login`, `POST /app/logout` | Login retorna 200 com cookie, ou 401. Logout devolve 204 e limpa o cookie. |
| `POST /app/password-reset/request`, `/verify`, `/confirm` | Solicita com e-mail e nome, verifica com e-mail e código, confirma com `reset_token` e `nova_senha`. Respostas de sucesso 202, 200 e 204. |
| `GET /app/ficha`, `PUT /app/ficha` | Sessão obrigatória. Lê ou grava `nome_personagem` e `campos`, incluindo metadados de nível/foto na resposta. |
| `GET /app/foto`, `PUT /app/foto` | Sessão obrigatória. GET retorna JPEG ou 404. PUT recebe bytes com tipo MIME e retorna 204, 413, 415 ou 422 conforme o caso. |

| Variáveis do Compose | Uso |
| --- | --- |
| `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` | Conexão da API. Nos padrões locais `mysql`, `3306`, `mushoko`, `mushoko_app`. A senha é obrigatória. |
| `MYSQL_ROOT_PASSWORD` | Obrigatória para o Compose, encaminhada só ao MySQL. Em volume existente, o entrypoint não troca credenciais. |
| `MONGO_URI`, `MONGO_DATABASE` | Padrões do Compose `mongodb://mongo:27017` e `mushoko`. |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM`, `SMTP_STARTTLS`, `SMTP_USER`, `SMTP_PASSWORD` | SMTP da recuperação. Compose usa Mailpit, porta 1025 e STARTTLS desligado no ambiente local. O código fora do Compose tem padrão de porta 587 e STARTTLS ligado quando SMTP está configurado. |
| `SITE_PORT`, `MAIL_PORT`, `COOKIE_SEGURO` | Portas locais 8080 e 8025. Compose usa `COOKIE_SEGURO=0` para HTTP local. O código fora do Compose assume cookie seguro. |

O `Dockerfile` monta a wheel Rust, instala dependências Python e serve
a aplicação como UID/GID `10001`. A pasta `reference/` e o ambiente
local ficam fora do contexto de build. Consulte [mvp.md](mvp.md) antes de
executar contra um volume existente.


## Atlas · BE-01

GET /app/atlas retorna somente WorldGeometry. Com o frontend instalado,
GET /app/atlas/ serve a interface. Os sete contratos públicos ficam em
`/src/ATLAS/contracts/<Modelo>.schema.json`. MapViewport usa center.x e
center.y normalizados e zoom entre 0.25 e 25. Regras entre registros,
como isolamento por campaign_id, são verificadas no backend.
Regenerar na raiz com `PYTHONPATH=src python3 -m ATLAS.backend.models`.
Verificar com `PYTHONPATH=src/CORE/python python3 -B -m unittest discover -s src/CORE/python/tests -p test_atlas.py -v`.


## Atlas · Catálogo

Dados MIT de Gabriel Alves em https://github.com/ynixt/mushoku-tensei-world-atlas/tree/01528b5bb957630a11500d0f3089af559c9df64f/data
com licença e manifesto de blobs em src/CORE/data. Na raiz, com PyYAML 6.0.4 disponível apenas para importação, execute
`PYTHONPATH=src python3 -m ATLAS.backend.services.import_catalog`.
O importador valida os 105 arquivos e gera records.json e index.json em storage/atlas/catalog.
Reinicie a API após importar. GET /app/atlas/catalog aceita q, categoria, continente, limit e offset.
Sem limite retorna todas as localidades ativas para FE-04. A paginação retorna total, limit e offset.
A ilha ogre-island fica fora dos cinco polígonos e tem continente nulo.
O carregador migra índices v0 em memória. A imagem de produção inclui apenas o índice gerado.
Teste com `PYTHONPATH=src/CORE/python python3 -m unittest discover -s src/CORE/python/tests -p 'test_atlas*.py'`.


## Atlas · Campanhas

Em /app/atlas, POST /campaigns cria uma campanha para a sessão atual.
GET /campaigns/{uuid} retorna role. O mestre adiciona uma conta existente com POST /campaigns/{uuid}/players (email).
PUT /campaigns/{uuid}/notes/{id} recebe text e DELETE remove a nota.
GET /catalog/{id}?campaign_id={uuid} inclui master_notes somente para o mestre.
O volume atlas_campaigns guarda JSON e backup anterior em storage/atlas/campaigns.
Use disco Linux local com flock. SHA-256 detecta corrupção acidental.
Para testar, use MySQL descartável em 127.0.0.1, configure DB_* e execute
`MUSHOKO_TEST_MYSQL=1 PYTHONPATH=src/CORE/python python3 -m unittest discover -s src/CORE/python/tests -p 'test_atlas*.py'`.


## Atlas · Localidades e grupo

Sob /app/atlas/campaigns/{uuid}, GET e POST /locations listam e criam localidades.
Envie name, continent_id e point com x e y normalizados. GET /locations/{id} consulta.
PUT e DELETE exigem ?version=N e retornam 409 para versão antiga.
POST /party/move aceita location_id ou point. GET /party retorna a posição atual.
GET /party/history inclui a posição atual. A resposta da campanha separa party das posições anteriores em history.
O movimento preserva nome e coordenadas daquele instante mesmo após edições. Para excluir a localidade atual, mova o grupo primeiro.
Somente o mestre pode alterar dados e consultar mover_id.
Verifique com a suíte Atlas e MySQL descartável descritos em Campanhas.


## Atlas · Pins e backups

Sob /app/atlas, use campaign_id na consulta de /pins, /backup e /restore.
GET /pins aceita categoria, continente, visibilidade, limit e offset. POST cria.
GET, PUT e DELETE usam /pins/{id}. A variante /campaigns/{uuid}/pins também está disponível.
Use title, point, category, continent_id, markdown e visibility (mestre, publico ou jogador).
Para jogador, envie owner_id de um participante. Com um único jogador o servidor pode inferir o destinatário.
Somente participantes veem pins públicos. Apenas o mestre altera pins.
POST /backup retorna id e SHA-256. GET /backup/{id}/download exporta o arquivo.
POST /restore recebe o JSON baixado na mesma campanha ativa, preserva participantes atuais e incrementa a revisão.
SHA-256 verifica corrupção acidental. Guarde o arquivo fora do volume e proteja as notas privadas.
A recuperação pela API exige campanha legível para autenticar o mestre.
Verifique com a suíte Atlas usando MySQL descartável descrita na seção Campanhas.


## Atlas · BE-10

CSP e limite por conta no processo único. Consulte src/ATLAS/tests/BE10.md para operação e carga.

### Ficha do painel
O botão Ficha abre /app/grimorio/pages/index.html na sessão do site. A API
/app/grimorio/api/sheets/me obtém o proprietário pela sessão. O primeiro
acesso projeta nome, raça, atributos numéricos compatíveis, PV, PM e foto
anteriores. A biografia registra os demais valores para revisão. Salvar grava
a tabela grimorios e o nome da conta em transação, com revisão otimista.
A foto original do painel e o JSON legado permanecem independentes.
O Atlas abre location_id e encaminha campaign_id quando presente. A API
do Atlas continua responsável por autorizar conteúdo da campanha.
O Atlas aberto pelo Grimório usa outra aba da mesma origem. Voltar à ficha fecha a aba do mapa e conserva o estado na aba original. A prévia consulta o catálogo com campaign_id e exibe somente dados públicos.

Para associar uma imagem pública a uma cidade, inclua src/ATLAS/web/cities/<id>.webp (também aceita .jpg e .png) e reconstrua o serviço site. Use somente imagens públicas nessa pasta. Conteúdo de campanha permanece na API autenticada.

Arena VTT v1 · contratos propostos em [CONTRACT.md](../src/arena/schemas/CONTRACT.md). Prefixo /app/arena, sessão compartilhada, MySQL e validação espacial Rust. Ainda sem rotas em execução.
Arena 02 · POST /api/arena/{encounter_id}/map/analyze aceita imagem binária com ticket restrito. Alias /app/arena/encounters/{encounter_id}/map/analyze usa sessão. Contratos somente, sem endpoints ativos.

## Arena VTT · núcleos após 04C

O [backend isolado](../src/arena/backend/README.md) usa o [motor Rust](../src/arena/engine_rust/README_ENGINE.md) via PyO3. A integração ao site permanece prevista para 07. O servidor verifica sessão, propriedade, turno e revisão. Somente o Rust define `allowed` e EPS. Em Normal e Dash, aceita o orçamento exato e +EPS/2. Recusa +2×EPS, colisão e orçamento indefinido. O backend exige true literal, distâncias finitas não negativas e motor disponível.

Somente o mestre autenticado fora de VIEW_AS recebe o estado integral. Na visão pública ou simulada, observadores e luzes vinculadas a tokens gm_only ficam excluídos. Exploração não concede visibilidade atual. A chave public-light-v2 separa a memória por campanha, encontro, perspectiva, mapa e recorte. Sem proveniência por polígono, o histórico antigo permanece armazenado e fora da projeção. As áreas antigas exigem nova exploração.

Dependem de autorização do Pedro as alterações no Docker, novas dependências, a fórmula definitiva de deslocamento e a reconciliação automática de HP, Mana e Touki (stamina) com a Ficha.
