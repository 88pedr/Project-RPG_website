# Backlog do SITE_MUSHOKO

**Base** · estado revisado em 28/12/2026 no commit `ca1c3fa`.

[Regras](rule.md) · [Memória](memory.md) · [PRD](PRD.md) · [Arquitetura](arquiteture.md) · [Design](design.md)

## Como executar

Escolha **uma tarefa por vez** na maior prioridade aplicável e resolva
suas dependências. Registre a evidência de aceite e só depois marque a
tarefa. Um item condicionado à publicação fica pendente até essa decisão.
A revisão atual não identificou P0 confirmado para o funcionamento local.

## 🔴 P0 · Bloqueadores de publicação

- [ ] **MVP-01 · P0 · Definir a mídia que pode ser publicada.** Arquivos
  `src/APP/midia/`, `reference/`, `docs/PRD.md`. **Dependência** ·
  decisão do Pedro sobre publicação e autorização dos arquivos.
  **Aceite** · inventário aprovado com origem, autorização ou substituto
  para cada mídia distribuída. **Validação** · comparar inventário com os
  arquivos do build e testar a transição e o áudio resultantes.
- [ ] **MVP-02 · P0 · Definir o ambiente além do localhost.** Arquivos
  `docker-compose.yml`, `.env.example`, `sessao.py`, `docs/mvp.md`.
  **Dependência** · aprovação do destino e de eventuais serviços pelo Pedro.
  **Aceite** · perfil de implantação com HTTPS, cookie seguro, acesso
  restrito aos bancos e SMTP apropriado. **Validação** · teste em ambiente
  isolado equivalente, sem expor segredos nem volumes locais.

## 🟠 P1 · Correções e verificações importantes

- [x] **MVP-03 · P1 · Retirar e-mails dos avisos de autenticação.**
  Arquivo `src/CORE/python/db.py`. **Dependências** · nenhuma.
  **Aceite** · avisos de duplicidade e senha incorreta mantêm contexto
  sem registrar o endereço. **Validação** · reproduzir com contas fictícias
  e inspecionar logs sem alterar as respostas HTTP.
- [x] **MVP-04 · P1 · Versionar a regressão de sessão e isolamento.**
  Arquivos `src/CORE/python/tests/test_api.py`, `sessao.py`,
  `ficha.py`, `foto.py`. **Dependência** · MySQL de teste.
  **Aceite** · suíte prova 401 anônimo, isolamento entre duas contas e
  revogação por logout. **Validação** · rodar a suíte Python com dados
  fictícios. Consulte [instruções de execução](mvp.md#regressão-http).
- [ ] **MVP-05 · P1 · Verificar migração de esquema anterior.**
  Arquivos `init.sql`, `recuperacao.py`, `sessao.py`, `ficha.py`,
  `foto.py` e `docs/mvp.md`. **Dependência** · fixture descartável com o
  esquema anterior. **Aceite** · migração repetível preserva conta legada
  e permite iniciar com o usuário de aplicação. **Validação** · verificar
  esquema e login antes e depois de duas inicializações.
- [x] **Regressão de recuperação e privacidade** · Testes HTTP com MySQL
  descartável e SMTP simulado em `src/CORE/python/tests/test_api.py`.
  Cobrem expiração, uso único, cinco erros e revogação de duas sessões.

- [ ] **MVP-06 · P1 · Avaliar abuso do login e da recuperação.**
  Arquivos `main.py`, `recuperacao.py` e `db.py`. **Dependências** ·
  definir limites de uso com Pedro antes de endurecer a política.
  **Aceite** · limites de entrada e frequência documentados para ambos
  os fluxos, preservando a recuperação legítima. **Validação** · entradas
  malformadas e carga controlada no ambiente de teste. O código já
  limita tentativas do código de recuperação.
- [x] **MVP-07 · P1 · Respeitar movimento reduzido no acesso.**
  Arquivos `src/APP/front.js`, `style.css` e `docs/animacao.md`.
  **Dependências** · nenhuma. **Aceite** · órbita, selo e luzes ficam estáticos
  com a preferência ligada, e a tela continua funcional.
  **Validação** · confirmar preferência ligada/desligada e navegação por teclado.
  - [x] Validar órbita automática, opção de movimento na aba e vídeo com Sylphie até o fim em Chromium desktop e móvel emulado.

## 🟡 P2 · Melhorias funcionais

- [ ] **MVP-08 · P2 · Revisar salvamento e saída da ficha.**
  Arquivos `ficha.html`, `ficha.js`, `pt-BR.json`. **Dependência** ·
  validar o significado de sair com alterações em aberto.
  **Aceite** · distinguir alterações pendentes, sucesso e erro sem perder
  entradas em falha recuperável. **Validação** · salvar, interromper
  requisição e tentar voltar à mesa em desktop e celular.
- [ ] **MVP-09 · P2 · Definir o primeiro card jogável.**
  Arquivos `docs/PRD.md`, `docs/task.md`, `src/APP/painel.js`.
  **Dependência** · Pedro escolher Combate, Itens ou Mapa.
  **Aceite** · um fluxo mínimo aprovado, com ações, dados e limites
  descritos. **Validação** · revisar o fluxo contra a mesa atual.
- [ ] **MVP-10 · P2 · Definir prontidão dos serviços.**
  Arquivos `main.py`, `catalogo.py`, `docker-compose.yml`.
  **Dependência** · decidir o que pode operar com MongoDB indisponível.
  **Aceite** · distinguir resposta de vida do processo e disponibilidade
  das dependências necessárias ao fluxo. **Validação** · interromper
  um banco de teste de cada vez e observar o estado e os fallbacks.

## 🔵 P3 · Refinamento visual e performance

- [ ] **MVP-11 · P3 · Auditar teclado e contraste.** Arquivos
  `style.css`, `painel.css`, `ficha.css`, `index.html` e
  `ficha.html`. **Dependências** · nenhuma. **Aceite** · matriz com foco,
  contraste e ordem de navegação nos fluxos principais.
  **Validação** · teclado, zoom e viewport estreita, incluindo modais
  e seletor de foto.
- [ ] **MVP-12 · P3 · Medir transição em rede lenta.** Arquivos
  `transicao.js`, `textos.js`, `src/APP/midia/`. **Dependências** ·
  nenhuma. **Aceite** · registrar tamanho transferido, tempo até mesa
  e comportamento sob falha antes de decidir uma otimização.
  **Validação** · comparar duas velocidades no navegador com cache frio e quente.

## ⚪ P4 · Evoluções futuras

- [ ] **MVP-13 · P4 · Avaliar campanhas e múltiplos personagens.**
  Arquivos `docs/PRD.md`, `docs/arquiteture.md`.
  **Dependência** · definir papéis, permissões e objetivo do MVP seguinte
  com Pedro. **Aceite** · decisão de produto e proposta de migração
  documentadas. **Validação** · verificar compatibilidade com a ficha
  única e o isolamento atuais antes de aprovar uma mudança estrutural.

## Marcos concluídos

- [x] **MVP-90 · P1 · Integrar contas, transição, mesa e catálogo.**
  Arquivos `main.py`, `recuperacao.py`, `catalogo.py`,
  `front.js`, `transicao.js` e `painel.js`. **Dependências** · redes e
  bancos de teste disponíveis. **Aceite** · criar conta, entrar, abrir a mesa,
  redefinir a senha e editar texto sem rebuild. **Validação** · Docker
  isolado, Chromium e API no commit `ca1c3fa`.
- [x] **MVP-91 · P1 · Persistir ficha e foto isoladas por conta.**
  Arquivos `ficha.py`, `foto.py`, `sessao.py`, `ficha.html`,
  `ficha.js` e `foto.js`. **Dependência** · MVP-90.
  **Aceite** · salvar e reencontrar ficha e foto depois de novo login.
  **Validação** · desktop e celular, upload inválido, revogação e
  isolamento entre duas contas em `ca1c3fa`.
- [x] **MVP-92 · P2 · Escrever a base de orientação dos agentes.**
  Arquivos `AGENTS.md` e os seis documentos de orientação em `docs/`.
  **Dependências** · revisão do Git, código, interface, bancos e fontes
  oficiais. **Aceite** · leitura inicial, regras, arquitetura, PRD,
  design, tarefas e memória interligados. **Validação** · checagem local
  de arquivos, links e escopo da alteração. Entrega de 28/12/2026.

- [x] FE-01/02 — Grade e câmera isoladas verificadas em Chromium (src/ATLAS/tests/camera.cjs).
- [x] Integrar /app/atlas/ e validar com o servidor real.

- [x] BE-01 · Sete contratos, estrutura modular e rota pública de geometria. Cobertura em `test_atlas.py`.

- [x] FE-03 e FE-04 com catálogo simulado em camera.cjs.
- [x] Confirmar rota e filtros do catálogo com BE-02/03.
- [ ] Confirmar limites continentais provisórios.

- [x] BE-02/03 · Importar, validar e consultar o catálogo com paginação e filtros.

- [x] FE-03 a FE-05 públicos, cinco tipos no Chromium.
- [x] Validar notas em duas sessões reais após recarga.

- [x] BE-04/05 · Persistência, perfis por campanha e notas privadas.

- [x] FE-06 e FE-07 com campanha simulada em camera.cjs.
- [x] Conferir histórico e posições com BE-07 autenticado.

- [x] BE-06/07 · Localidades versionadas, movimentação e histórico do grupo.

- [x] BE-08/09 · Visibilidade de pins, exportação e restauração validadas.

- [x] FE-08/09 e fluxo M5 em duas contas com recarga e segunda campanha intacta.
- [ ] Validar visibilidade individual por ID e revisão independente na fase 6.

- [x] FE-10 medido em Chromium e documentado em src/ATLAS/tests/FE10.md.
- [ ] Corrigir cadência da câmera, revisar WCAG com leitor de tela e repetir em CI.

- [ ] BE-10 · Reduzir p95 de catálogo e pins antes da publicação.

- [x] Entrada automática e controle de áudio independente verificados com media.cjs.
- [x] Abrir Mesa e Forja pelo painel com persistência da ficha por sessão e conta MySQL.
- [x] Unificar cabeçalho da ficha e Atlas, prévias e retorno à edição.
- [x] Testar imagens opcionais, permissões cruzadas e retorno com rascunho no Atlas.
- [x] Arena 02 · definir contratos e exportar esquema. Revisão pendente antes dos núcleos.
- [x] Especificar análise direta de imagem e autenticação compatível com o cookie /app.


## Arena VTT · retomada 05 a 10

Grupo `2876c476-234e-4516-ad38-612abfdf0f8e`, execução original `0fd8afc6-2f23-4aab-8cac-a4cea65a966b`. Instruções conferidas na sessão 01a2d3b2-1856-75e3-9791-e35e8181b3be. Ordem e entregas do chat.log, linhas 346–347. Os critérios de aceite estão nas instruções e entregas originais. A dependência indica a ordem do plano.

- [x] 03 e 04A–04C · núcleos corrigidos e reauditoria aprovada. Ver [memória](memory.md).
- [ ] Revisar a consolidação 04D antes de autorizar a retomada. O plano abaixo não iniciou.

### 05 — Canvas tático, iluminação e tokens

**Responsáveis** @CODEX-SECUNDARIO

**Dependência** Auditoria 04 aprovada pela 04C e revisão da 04D

Implementar exclusivamente em src/arena/ui/, utilizando os contratos, bindings e auditoria anteriores. Aplicar as skills de frontend, acessibilidade, desempenho e testes em navegador. Construir Canvas 2D modular com pan, zoom, scroll, pinça, coordenadas consistentes e renderização eficiente. Renderizar em ordem mapa base com recorte e vinheta, grid quadrada ou hexagonal e terreno dinâmico, tokens e pins, teto com transparência automática de 30% conforme regra documentada, camada exclusiva do mestre e iluminação com névoa e memória de exploração. Consumir a engine Rust/WASM real. Implementar seleção múltipla, tokens de 1x1 a 3x3, retratos da ficha, molduras por rank, auras de Mana e Touki, condições com rodadas, barras animadas de HP com faixa de dano atrasado em aproximadamente 450ms, recursos e indicadores flutuantes. Implementar arrasto com fantasma na origem, trajetória tracejada, setas, waypoints por Espaço e clique direito, distância em metros formatada em português, estados visuais e textuais, bloqueios, templates AoE, Alt+Clique para ping e foco de câmera pelo mestre. Respeitar redução de movimento e oferecer alternativas de interação. Medir desempenho em cenário documentado.

- [ ] **Entrega esperada** Tabuleiro modular consumindo os bindings reais, seis camadas funcionais, tokens animados, medição ao vivo, iluminação e testes visuais e funcionais com medições iniciais.

### 06 — Interface, gavetas e experiência de combate

**Responsáveis** @CODEX-SECUNDARIO

**Dependência** 05

Completar a interface exclusivamente em src/arena/ui/, seguindo docs/design.md, a identidade visual da Ficha e do Atlas e os componentes compartilhados existentes. Priorizar o mapa sem molduras ornamentais desnecessárias. Criar barra lateral retrátil de 48px com gavetas translúcidas: Dados 3D com fórmulas, skins e rolagem secreta; Tokens e Pins com biblioteca da ficha, edição e drag-and-drop; Camadas com visibilidade, bloqueio e seleção; Mapa e Iluminação com upload, análise de grid, calibrador, recorte, vinheta, ambiente, paredes, portas, luzes e Ver como Jogador; Histórico de Combate clicável. Integrar o overlay real de dados. Criar carrossel superior de iniciativa com retratos, HP, rodada, destaque, alertas visuais e sonoros configuráveis e próximo turno. Criar mini-hotbar inferior com favoritos da ficha, movimento restante, rolagens e áreas de magia em um clique. Integrar Ctrl+Z ao servidor e tratar desconexão, carregamento, erros e permissões. Validar desktop 1368x768 e mobile 390x844, teclado, toque, foco, contraste e redução de movimento. Não utilizar controles genéricos inconsistentes com o projeto.

- [ ] **Entrega esperada** Experiência de mesa completa com cinco gavetas, tracker de iniciativa, hotbar, dados 3D, estados responsivos e capturas reais para revisão.

### 07 — Integração definitiva ao site principal

**Responsáveis** @CODEX-WORKSPACE

**Dependência** 06 e autorizações de integração

Integrar as entregas anteriores diretamente ao SITE_MUSHOKO. Alterar somente backend, schemas e arquivos externos estritamente necessários e previamente autorizados para rotas, navegação, dependências, banco, Docker, autenticação, Ficha, Atlas e documentação. Não alterar os módulos de propriedade do CODEX-SECUNDARIO. Registrar acesso à Arena pelo painel e contexto de campanha, reutilizar a navegação compartilhada e garantir retorno correto à origem com preservação de rascunhos. Conectar ficha real ao token, retrato, HP, Mana, Touki, velocidade e favoritos; conectar Atlas a location_id, ambiente e clima disponíveis. Integrar Rust via PyO3 no servidor e WASM no navegador, com validação autoritativa de ações. Garantir armazenamento permanente MySQL, permissões por campanha, migrações aditivas e preservação de dados. Verificar WebSocket através da infraestrutura real do projeto. Executar o fluxo completo autenticado no site principal com dados isolados. Atualizar documentação, memória e checklist conforme as regras locais. Não depender de servidor de demonstração.

- [ ] **Entrega esperada** Arena acessível pelo site principal autenticado, integrada à Ficha e ao Atlas, com persistência, validação pelo servidor, navegação consistente e testes de integração aprovados.

### 08 — Homologação independente em paralelo

**Responsáveis** @CODEX-PESSOAL, @opencode-programador

**Dependência** 07, duas frentes em paralelo

Realizar homologação independente sem modificar arquivos do projeto, utilizando dados descartáveis e ambientes isolados. CODEX-PESSOAL: revisar arquitetura, contratos, segurança defensiva, autorização por campanha e encontro, propriedade dos tokens, filtragem de informações do mestre em todos os canais, modos de HP, rolagens secretas, reconexão, undo, validação autoritativa dos movimentos e preservação dos dados existentes. opencode-programador: executar testes funcionais pelo navegador com pelo menos um mestre e dois jogadores simultâneos, cobrindo upload, grid de 64px, mapa sem grade, recorte, grid hexagonal, zoom, tokens, portas, iluminação, exploração, condições, iniciativa, dano, dados, áreas de magia, gavetas, favoritos, pings, foco, histórico, reconexão e retorno ao painel, Ficha e Atlas. Verificar desktop 1368x768 e mobile 390x844 emulado, teclado, toque, acessibilidade e regressões. Medir FPS, tempo de frame e comportamento durante arrasto, registrando hardware, navegador, quantidade de tokens, paredes, luzes e resolução. Não presumir 60 FPS. Produzir evidências e classificar defeitos por severidade. Falhas impeditivas devem interromper o avanço normal e ser comunicadas.

- [ ] **Entrega esperada** Dois relatórios independentes com evidências, métricas reais, cobertura dos requisitos, limitações, problemas reproduzíveis e critérios de correção.

### 09 — Correções e refinamento pelos agentes Astra

**Responsáveis** @CODEX-WORKSPACE, @CODEX-SECUNDARIO

**Dependência** Ambos os relatórios de 08, correções em paralelo

Receber os dois relatórios completos da homologação e corrigir exclusivamente os achados pertinentes a cada escopo, sem introduzir funcionalidades adicionais. CODEX-WORKSPACE: backend, schemas, persistência, autenticação, integração, infraestrutura autorizada e documentação global. CODEX-SECUNDARIO: engine_rust, dice3d e ui, incluindo precisão matemática, desempenho, acessibilidade e acabamento visual. Adicionar testes de regressão pertinentes antes das correções. Preservar os contratos compartilhados; incompatibilidades que exijam alteração coordenada devem ser comunicadas antes de prosseguir. Se não houver achados em determinado escopo, apenas revalidar a entrega sem produzir mudanças artificiais. Apresentar evidências de resolução para cada problema.

- [ ] **Entrega esperada** Matriz de achados resolvidos e revalidados, testes de regressão, métricas atualizadas e ausência de problemas críticos ou impeditivos.

### 10 — Revalidação final e entrega para Pedro

**Responsáveis** @CODEX-WORKSPACE

**Dependência** Revalidação das duas frentes de 09

Consolidar as entregas e evidências das etapas anteriores. Reexecutar testes Python, Rust, WASM, bindings, contratos e integração pelo navegador no site principal, incluindo multiplayer, privacidade, reinicialização, persistência e regressões de Ficha e Atlas. Confirmar que as correções resolveram os achados independentes. Verificar documentação atualizada, arquivos modificados, estado Git e preservação de dados. Produzir capturas reais da Arena do mestre e do jogador, tabuleiro, gavetas, iluminação, dados, movimentação, turnos e experiência mobile. Apresentar tabela de requisitos implementados, testes e códigos de saída, desempenho medido, limitações reais, instruções de uso e caminhos dos arquivos relevantes. Iniciar ou manter ativo o site principal local, confirmar HTTP 200, navegação autenticada até a Arena e funcionamento do WebSocket. Solicitar abertura no navegador padrão se disponível. Não declarar conclusão integral com testes faltantes ou bloqueios pendentes. Não realizar commit, push ou publicação externa.

- [ ] **Entrega esperada** Arena integrada e disponível para avaliação de Pedro no site principal, com URL confirmada, evidências visuais, relatório de segurança, testes completos, métricas de desempenho e documentação atualizada.
