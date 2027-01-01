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
