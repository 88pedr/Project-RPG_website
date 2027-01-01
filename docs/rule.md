# Regras obrigatórias dos agentes

[Memória](memory.md) · [Arquitetura](arquiteture.md) · [PRD](PRD.md) · [Design](design.md) · [Tarefas](task.md)

## Fluxo de trabalho

```mermaid
flowchart TD
    A["Receber solicitação"] --> B["Ler regras e memória"]
    B --> C["Consultar PRD e arquitetura"]
    C --> D["Consultar design e tarefas"]
    D --> E{"Exige nova tecnologia ou mudança estrutural?"}
    E -->|Sim| F["Solicitar aprovação do Pedro"]
    F -->|Aprovado| G["Implementar"]
    E -->|Não| G
    G --> H["Testar e validar"]
    H --> I["Atualizar documentação"]
    I --> J["Registrar na memória"]
    J --> K["Atualizar checklist"]
    K --> L["Entregar resultado"]
```

Leia também o `AGENTS.md` aplicável e as instruções específicas dos
arquivos afetados. Confira o código, seus consumidores, o Git e os testes
antes de começar. Identifique uma tarefa e seu critério verificável. Se a
aprovação estiver pendente, pause a parte que depende dela e avance somente
o trabalho independente autorizado.

## Stack e limites de mudança

- Use HTML, CSS, SVG, JavaScript nativo e APIs do navegador no frontend.
  Use Python 3.13, FastAPI, Uvicorn e as dependências já declaradas na API.
  Consulte a [lista com versões](arquiteture.md#stack-verificada).
- Use MySQL para contas, sessões, ficha e foto. Use MongoDB para textos.
  Use Docker Compose para o ambiente local e Mailpit para e-mails de teste.
  Preserve o papel experimental do módulo Rust.
- Use Git, ferramentas de inspeção e os testes existentes disponíveis no
  ambiente. Execute ferramentas locais com o escopo da tarefa e sem
  instalar ou substituir componentes por conveniência.
- **Qualquer nova tecnologia, framework, biblioteca, dependência, serviço
  externo ou mudança estrutural exige aprovação prévia do Pedro.**
  Apresente necessidade, impacto, alternativas dentro da stack e plano
  de validação antes de solicitar a decisão.

## Implementação e revisão

| Assunto | Regra |
| --- | --- |
| Escopo | Faça a menor mudança legível que atende ao comportamento solicitado. Preserve contratos públicos, nomes de arquivos do proprietário e dados anteriores. Se código e documentação divergirem, registre a divergência e verifique o comportamento antes de mudar o contrato. |
| Modularização | Separe apresentação, sessão, recuperação, ficha, foto e catálogo. Reutilize funções, validações e componentes existentes antes de criar outros. Use `src/APP` para a interface e `src/CORE/python` para a API e persistência. |
| Nomes e arquivos | Use termos do domínio e siga a convenção do módulo. Organize mídia de execução em `src/APP/midia` e mantenha referências em `reference`. Reuse chaves planas de catálogo, com nomes estáveis como `ficha.salvar`. |
| Credenciais | Deixe segredos no ambiente e valores ilustrativos em `.env.example`. Nunca os inclua no Git, documentos, logs ou saídas. A senha root pertence ao MySQL. Revise os arquivos preparados para commit e as saídas de depuração. |
| Entradas e autorização | Valide entradas no servidor, use parâmetros SQL, renderize texto como texto e autorize ficha e foto pela sessão. Preserve a validação de formato, tamanho e decodificação de imagens. Use dados fictícios na QA. |
| Bancos | Faça migrações repetíveis. Verifique banco vazio e esquema anterior, com dados de teste e volumes isolados. Planeje recuperação e backup antes de tocar dados reais. Preserve edições no MongoDB ao introduzir novas chaves. |
| Visual | Reutilize tokens, componentes, tipografia e padrões de [design](design.md). Revise carregamento, erro, vazio, foco, teclado, largura estreita e movimento reduzido. |
| Performance | Evite transferências desnecessárias, mantenha a foto separada da ficha, preserve carregamento de mídia sob demanda e meça o fluxo afetado antes de otimizar. |
| Testes | Parta de um exemplo observável. Para bug, reproduza e cubra a regressão quando viável. Para mudança funcional, cubra o caminho principal e um erro relevante. Valide backend e navegador separadamente e declare verificações pendentes. |
| Git | Confira `git status --short --branch`, diffs e arquivos preparados. Preserve a árvore e o índice do usuário. Faça commit ou push quando solicitado e mantenha o commit restrito à tarefa. Evite ações destrutivas e nunca apague volumes sem autorização. |
| Documentação | Atualize o contrato, as etapas de operação e o design quando mudarem. Acrescente uma entrada datada à [memória](memory.md) para mudanças importantes e marque o [checklist](task.md) somente com evidência. |
| Bloqueios | Informe o bloqueio concreto, o impacto, a evidência e a decisão ou acesso necessário. Separe avaliação estática de teste funcional e corrija falhas reproduzíveis dentro do escopo. |

## Referências consultadas em 28/12/2026

| Fonte | Aplicação ao SITE_MUSHOKO |
| --- | --- |
| [Google · Instruções públicas do Gemini CLI](https://github.com/google-gemini/gemini-cli/blob/main/GEMINI.md) | Contexto local, limites de módulos e mudanças pequenas. Começar por verificações direcionadas e ampliar só quando o risco exigir. |
| [OpenAI · Instruções com AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md) | Entrada enxuta na raiz e regras específicas junto ao projeto. Facilita a retomada sem repetir os seis documentos em cada sessão. |
| [Microsoft · Estratégias de implantação segura](https://learn.microsoft.com/en-us/azure/well-architected/operational-excellence/safe-deployments) | Incrementos pequenos, verificações de saúde e testes isolados. Reduz o impacto de falhas de configuração e migração. |
| [OWASP · Upload de arquivos](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html) | Autorização, verificação do conteúdo e limite de tamanho. Evita depender da extensão ou do tipo indicado pelo navegador. |
| [W3C · WCAG 2.2](https://www.w3.org/TR/WCAG22/) | Critérios para teclado, foco, contraste e adaptação de layout. Orienta verificações sem substituir a validação da interface real. |
| [GitHub · Diagramas em Markdown](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/creating-diagrams) | Blocos Mermaid com sintaxe comum ao GitHub. Mantém fluxos revisáveis no mesmo diff da documentação. |
