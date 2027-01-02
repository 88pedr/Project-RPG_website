# Memória do SITE_MUSHOKO

**Última atualização — 29/12/2026** · datas no horário da Bahia.

[Regras](rule.md) · [Arquitetura](arquiteture.md) · [PRD](PRD.md) · [Design](design.md) · [Tarefas](task.md)

## Como registrar

Toda mudança importante exige uma entrada nova neste arquivo. Acrescente-a
ao fim do histórico, preserve os registros anteriores e atualize a data do
cabeçalho. Registre data, contexto, decisão e motivo, arquivos e dados
afetados, verificações, pendências e commit quando disponível. Identifique
se o fato vem do Git, de uma validação ou de uma decisão do Pedro. Preserve
a distinção entre protótipo, alteração aplicada e publicação. Se uma
decisão mudar, registre a revisão em uma entrada nova.

## Histórico

| Data | Decisão, mudança ou evidência | Git |
|---|---|---|
| 12–26/10/2026 | O repositório foi iniciado e recebeu experimentos de HTML e arquivos de estudo do site de RPG. Ainda era uma base inicial de interface. | `0328d25`, `78040d0`, `d1a4264` |
| 22/12/2026 | A primeira etapa do frontend em HTML/JavaScript foi registrada. O histórico do GitHub e o trabalho local foram reunidos. | `82259f3`, `d6207bf` |
| 23/12/2026 | A reorganização criou `src/APP`, a base FastAPI em `src/CORE/python`, a área Rust, Docker e a documentação da animação do pergaminho. A compilação Rust ficou como estudo independente do fluxo web. | `b7a3ffe`, `d181e1d` |
| 25/12/2026 | O MySQL passou a ser a persistência de contas, com e-mail único e senha em hash Argon2id. Entraram cadastro, verificação de credenciais e configuração por ambiente. | `a2c89e6` |
| 26/12/2026 | A configuração do MySQL e os materiais da transição foram revisados. A gravação inicial era silenciosa. A primeira prévia recortou o contra-ataque da Eris e chegou a oferecer **Pular**. O painel provisório tinha dois GIFs e abria após a transição. | `442af29` para configuração e referências. Os protótipos ficaram nas cópias de teste. |
| 26/12/2026 | O cadastro passou a coletar o nome do personagem. A recuperação passou a usar Mailpit no ambiente local, resposta inicial genérica, código e autorização temporária de uso único. Cinco erros bloqueiam o código, e o nome pode ficar ausente nas contas anteriores. Testes da prévia confirmaram a senha nova e a rejeição da antiga. | Consolidado em `ca1c3fa` |
| 27/12/2026 | O catálogo `pt-BR` foi separado dos dados de conta. MongoDB guarda os textos editáveis, FastAPI oferece `GET /app/textos`, e o navegador recorre ao cache ou JSON inicial. A carga incorpora chaves ausentes preservando os valores existentes. Um texto editado foi observado no navegador e após reinício da API. | `ca1c3fa` |
| 27/12/2026 | A gravação com áudio substituiu o primeiro recorte. O clipe ativo usa 00:28,60–00:36,60 de `com_audio.mp4`. **Pular** saiu por decisão do Pedro. A mini Sylphie e os três pontos ficam sobre o vídeo. A trilha do usuário pausa antes do clipe e retorna depois da revelação diagonal. A falha do vídeo abre a mesa, e movimento reduzido usa indicador estático. | `ca1c3fa` |
| 27/12/2026 | A mesa ganhou panorama noturno e retirou os GIFs. Na revisão final, foram removidos o título de canto, os valores fictícios, HP e mana da mesa. A HUD ficou com miniatura, nome e nível inicial zero, além de controles de áudio e saída separados. Os três cards sem módulo exibem descrições. | `ca1c3fa` |
| 27/12/2026 | A ficha ganhou página própria, oito grupos, **Sem rank** nas maestrias e PV/PM em `0/0`. A foto ficou em tabela MySQL própria, vinculada à mesma conta, para carregar separadamente da ficha. O servidor limita o arquivo, decodifica e recodifica em JPEG. Sessão em cookie e autorização pelo servidor isolam fichas e fotos por conta. | `ca1c3fa` |
| 27/12/2026 | A integração final substituiu o provisionamento que dependia de interpolação em SQL pelo entrypoint do MySQL e variáveis explícitas do Compose. O MVP foi aplicado ao original e testado no Docker isolado, com validação de cadastro, recuperação, MongoDB, foto e ficha em desktop/celular. O commit local contém 34 arquivos. Oito referências preparadas e um PDF não rastreado ficaram fora. | `ca1c3faa9d610797cc4588f7bbb4456a06e2eb54` |
| 28/12/2026 | Pedro definiu os seis arquivos de `docs/` como referência permanente dos agentes. Foram preenchidos e ligados pelo `AGENTS.md`. A revisão conferiu as cinco tabelas MySQL e o catálogo ativo de 128 chaves na prévia. Registrou lacunas de prontidão e testes no backlog. | Documentação sem commit nesta entrega. |
| 29/12/2026 | MVP-03, 04 e 07. Logs sem e-mail e com código MySQL, cobertura HTTP, pausa dinâmica no login e exclusões no Git. Cópia isolada com três testes Python e dois tamanhos de tela no Chromium. | Revisão independente pendente |

## 30/12/2026 · Autenticação

CODEX-SECUNDARIO reduziu as respostas de cadastro e login, limitou entradas
de login e adicionou no-store e tratamento genérico de erros MySQL em
`main.py`. Cinco testes passaram em MySQL 8.4 descartável com SMTP simulado
(`tests/test_api.py`). Revisão independente pendente.

## Pendências e decisões em aberto

- Pedro revisará público, proposta de valor, ordem dos módulos e condições de publicação no [PRD inicial](PRD.md).
- A exposição pública depende de decisões de mídia, ambiente e proteção dos dados. O MVP foi validado localmente.
- A suíte HTTP versionada e a validação de acessibilidade ainda precisam avançar. O [backlog](task.md) guarda os critérios.
- O estado de publicação deve ser consultado pelo Git. Na revisão de 28/12, `main` e a referência local `origin/main` apareciam alinhadas. Essa observação não determina quando ocorreu a atualização do remoto.

### 30/12/2026 · Movimento na entrada

O modo reduzido pausava a órbita e omitia o clipe. O botão **Animações e vídeo** permitia ativar ambos na sessão da aba. Chromium em 1366×768 e 390×844 emulado, com login e ficha simulados, confirmou órbita automática, Sylphie sobre o vídeo e evento `ended` aos 8 s. Ver `docs/animacao.md`.

## 30/12/2026 — Atlas FE-01 e FE-02

Grade SVG temporária e câmera em src/ATLAS/web/. Teste Chromium com geometria simulada em src/ATLAS/tests/camera.cjs. Montagem HTTP validada em /app/atlas/.

## 30/12/2026 · Atlas BE-01

Pydantic gera os sete schemas em `src/ATLAS/contracts`. A rota de geometria é independente do frontend. Testes em `src/CORE/python/tests/test_atlas.py`.

## 30/12/2026 — FE-03 e FE-04

Seletor e catálogo em src/ATLAS/web/catalog.js. Chromium passou com 3.312 registros simulados. Integração canônica validada em BE-02/03.

## 30/12/2026 · BE-02/03

3.312 registros de origem incluem 55 localidades. Chromium confirmou a busca Shária no FE-04 com FastAPI real. Sete testes Atlas passaram.

## 30/12/2026 — FE-03 a FE-05

Seletor, catálogo e cards públicos verificados no Chromium com FastAPI. Veja src/ATLAS/web/README.md.

## 30/12/2026 · BE-04/05

Dez testes Atlas passaram. Chromium confirmou a nota de Sharia apenas para o mestre após reload de duas sessões MySQL 8.4.

## 30/12/2026 — FE-06 e FE-07

Seis camadas em layers.js e 14 polígonos de territories.json. Chromium mediu 0 px de desvio com campanha simulada.

## 30/12/2026 · BE-06/07

Dez testes Atlas passaram com MySQL. Chromium exibiu a rota Buena–Sharia após reload e desvio zero do marcador na troca de base.

## 30/12/2026 · BE-08/09

Dez testes Atlas passaram com MySQL incluindo isolamento entre três contas. Chromium confirmou o pin secreto, revelação e recarga em duas sessões.

## 30/12/2026 — FE-08 e FE-09

Campanha, grupo e pins em campaign.js. M5 passou com Chromium, FastAPI e MySQL isolado em src/ATLAS/tests/m5.cjs.

## 30/12/2026 — FE-10

No-Go. M5 e Lighthouse passaram, mas pan e zoom ficaram abaixo de 60 Hz. Ver src/ATLAS/tests/FE10.md.

## 30/12/2026 · BE-10

No-Go por latência. Resultados k6 e Docker em src/ATLAS/tests/BE10.md.

## 31/12/2026 — Áudio e entrada

Órbita automática, vídeo após login e botão de bronze com preferência persistente. Testes em src/ATLAS/tests/media.cjs.
2027-01-01 · Painel integrado ao Grimório. Chromium em Compose isolado na porta 18446 confirmou duas contas, salvamento, retrato, recarga, conflito 409 e Roa. Dados originais preservados em tabelas separadas.
2027-01-01 · Navegação compartilhada e cidades interativas. Chromium autenticado na porta 8080 confirmou prévia, detalhes de Roa, teclado e retorno à Forja com rascunho em 1368×768 e 390×844.
2027-01-01 · QA Atlas isolada, três contas e duas campanhas. Acesso cruzado e escrita do jogador bloqueados (403), notas ausentes para jogador. Prévia de Roa com WebP temporário e Sharia sem imagem. Retorno manteve prévia e rascunho.
2027-01-01 · Arena 02. Contratos isolados em src/arena/schemas. Sete testes unittest e validação Draft 2020-12 de 19 exemplos válidos e 19 inválidos. Pendentes transporte Docker, fórmula de movimento e reconciliação.
Arena 02 · Revisão REST. Entrada binária direta, ticket restrito para /api e sessão para /app. Testes de contrato 10/10, 38 exemplos WebSocket conferidos. Nenhuma implementação HTTP.

## 01/01/2027 · Arena 04D

- 04A · CODEX-SECUNDARIO corrigiu o isolamento da iluminação privada e a paridade dos bindings. 12 testes Rust e 10 vetores WASM × PyO3 aprovados.
- 04B · CODEX-WORKSPACE removeu a comparação duplicada do orçamento e separou o histórico antigo. 54 testes Python e 46 subtestes aprovados. MySQL descartável, conexões 14–17, uma gravação aceita e três conflitos. Evidências em [autoridade](../src/arena/backend/tests/test_authority.py) e [concorrência](../src/arena/backend/tests/test_isolated.py).
- 04C · CODEX-PESSOAL aprovou o avanço. Reproduziu 51 testes Python e 46 subtestes, 12 Rust, 8 Node de dados 3D com 160 resultados e 10 vetores WASM × PyO3. Confirmou isolamento gm_only e autoridade do Rust. Luz, escuridão, recriação do hub e luz restaurada preservaram 96 polígonos individuais, 192 combinados e 96 do outro jogador, sem revelar inimigos no escuro. MySQL teve revisão documental apenas.
- 04D · Consolidação documental. Sessões reais, WebSocket via Docker, Chromium integrado e desempenho aguardam homologação. Ver [decisões](arquiteture.md) e [plano original](task.md#arena-vtt--retomada-05-a-10). O fluxo corretivo ocupa o registro ativo. A CLI instalada não oferece retomada por ID de execução e etapa. Preservar o histórico e aguardar revisão antes de qualquer continuação.
