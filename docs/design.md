# Sistema de design

**Base visual** · CSS e interface do commit `ca1c3fa`, revisão de 28/12/2026.

[Arquitetura](arquiteture.md) · [PRD](PRD.md) · [Regras](rule.md) · [Tarefas](task.md) · [Memória](memory.md)

## Identidade e paleta

O acesso usa pergaminho, textura discreta, moldura dourada de traço fino
e arte central cercada por anéis celestes. A mesa muda para azul-noite
com panorama e dourado envelhecido. A ficha mantém as cores internas
em uma superfície própria, com leitura voltada a formulários longos.

| Uso | Valores atuais | Fonte |
| --- | --- | --- |
| Papel e texto de acesso | `#ede5d6`, `#473422`, com degradê `#dcc8a7`, `#f2e8d7`, `#faefe0`, `#f0e4d1`, `#dbc5a2` | [style.css](../src/APP/style.css) |
| Acentos de acesso | `--ouro: #98754b`, `--azul: #414f76` e moldura translúcida `#98754b94` | [style.css](../src/APP/style.css) |
| Campos e ação principal | Campo `#fffaf0c9`, borda `#a78b62`, texto `#33271d`. Entrar de `#987541` a `#705027`, texto `#fffaef` | [style.css](../src/APP/style.css) |
| Modais de conta | Degradê `#fff8eb` a `#e8d5b5`, borda dupla dourada e fundo modal `#2b2019a8` | [style.css](../src/APP/style.css) |
| Clipe e indicador | Diálogo `#1e1610`, fundo externo `#140e0bf2`. Indicador `#130f0ce8`, texto `#e4d2b1` | [style.css](../src/APP/style.css) |
| Mesa | Fundo `#0e1520`, texto `#efe5cf`, secundário `#bcb29d`, dourado `#c9a255`, moldura `rgba(201,162,85,.35)` | [painel.css](../src/APP/painel.css) |
| Superfícies da mesa | Card `rgba(20,29,43,.78)`, ativo `rgba(28,41,61,.9)`, HUD `rgba(10,16,26,.94)` | [painel.css](../src/APP/painel.css) |
| Funções da mesa | Combate `#a63a3a`, ficha `#c9a255`, itens `#d98a3c`, mapa `#4e8cc9` | [painel.css](../src/APP/painel.css) |
| Ficha e retrato | Fundo `#0e1520`, grupos `#141d2b`, botão `#26354a`, realce/foco `#e0bd76`. Espaço de foto `#354255` a `#151e2c` | [ficha.css](../src/APP/ficha.css) |

A sobreposição do panorama usa `rgba(10,14,22,.72)` no topo,
`rgba(10,14,22,.58)` ao centro e `rgba(10,14,22,.86)` na base.
Mantenha a legibilidade sobre a região clara antes de alterar a imagem.

## Tipografia e medidas

| Elemento | Configuração atual |
| --- | --- |
| Texto e títulos | Georgia, Times New Roman e remate serifado como fallback. Hierarquia por tamanho, borda e espaço. |
| Entrada | Campo `1rem/1.3`. Botão primário `1.16rem`, negrito, espaçamento `.055em`. Aviso em fonte de sistema `.9rem/1.2`, `.8rem` em tela estreita. |
| Mesa | Título `clamp(2.15rem,5.2vw,4rem)`, peso normal, entrelinha `1.13`. Card `clamp(1.16rem,2.13vw,1.65rem)`. |
| HUD | Nome `clamp(1.06rem,1.65vw,1.4rem)`, peso normal. Fonte de sistema para nível `.73rem` e controles `.78rem`. |
| Ficha | Título `clamp(1.75rem,4vw,3rem)`, peso normal. Campos herdam a fonte de leitura. |
| Ritmo de acesso | Margem `clamp(12px,2.4vmin,30px)`, controle `clamp(44px,5.6vh,54px)`, intervalo `clamp(10px,1.5vh,15px)`. Acesso com largura máxima de `23rem`. |
| Mesa e cards | Área principal até `1050px`. Intervalo entre cards `12–24px`, altura mínima adaptativa `142–184px`, borda de acento de `3px`, raio `4px`. |
| Ficha | Conteúdo até `72rem`, margens internas `clamp(1rem,4vw,3rem)`, grupos separados por `1rem`. Campos com mínimo de `2.6rem`. |

## Composição das telas

```text
ACESSO                           MODAIS SOBRE O PERGAMINHO
┌ moldura e textura ──────────┐  ┌ cadastro ──────────────────────┐
│ arte 735:1094 + órbitas     │  │ título • nome • e-mail        │
│ aviso ou divisor            │  │ senha • confirmar senha       │
│ e-mail                      │  │ ação • status • cancelar      │
│ senha + mostrar             │  └───────────────────────────────┘
│            esqueceu a senha │  ┌ recuperação ───────────────────┐
│ Entrar / Criar conta        │  │ e-mail + nome → código        │
│         controle de áudio   │  │ → nova senha + confirmação    │
└─────────────────────────────┘  │ status e cancelar              │
                                 └───────────────────────────────┘

TRANSIÇÃO                        MESA
┌ clipe 1368:644 ─────────────┐  ┌ foto • nome e nível | som/sair ┐
│                             │  │ panorama escurecido           │
│                 Sylphie ••• │  │ título da mesa + divisor      │
└─────────────────────────────┘  │ combate            ficha      │
                                 │ itens              mapa       │
                                 └───────────────────────────────┘

FICHA
┌ voltar • título | retrato e envio ──────┐
│ identidade        | maestrias           │
│ atributos         | combate e recursos  │
│ traços            | magias e técnicas   │
│ inventário        | história            │
│ salvar ficha      | status              │
└─────────────────────────────────────────┘
```

- **Login** · Uma coluna central. Os avisos ocupam a área do divisor
  quando preenchidos. Arte e formulário se adaptam à altura, com
  rolagem em paisagem ou janela baixa. Entrar é o botão dourado e
  Criar conta é secundário claro. O controle de senha tem área de `44 × 44` px.
- **Cadastro** · Diálogo nativo até `27rem`, com título, campos
  empilhados e foco inicial no nome. A ação bloqueia durante o envio.
  Cancelar e o estado de erro ficam no próprio diálogo. A zona
  interna pode rolar quando a altura disponível é limitada.
- **Recuperação** · Reutiliza o diálogo do cadastro. Um formulário por
  etapa avança de e-mail e nome para código e nova senha. O status
  indica o resultado sem afirmar se a conta existe.
- **Carregamento** · Diálogo até `64rem` e altura até `100% - 2rem`.
  O vídeo tem limite de `75vh`. A Sylphie mede `34 × 34` px, e a caixa
  de status fica a `.55rem` da borda inferior e direita do vídeo.
- **Mesa** · HUD em duas regiões, com miniatura circular de `44px`,
  nome e nível à esquerda e ações à direita. A grade é duas por duas
  em largura ampla. Os cards têm ícone, descrição e marca d'água de
  opacidade `.075`. Foco acrescenta contorno dourado de `2px`.
  Em ponteiro com hover, o card sobe `4px` e aplica desfoque de `8px`.
- **Ficha** · Página separada, com link de retorno e formulário de
  foto no cabeçalho. Dois grupos lado a lado em largura ampla.
  Dentro de cada grupo, campos curtos têm duas colunas e textos
  longos usam a largura toda. PV e PM têm dois campos com separador
  visual. A página rola até a ação de salvar e seu status.

## Responsividade e rolagem

| Condição do CSS | Resultado |
| --- | --- |
| Login até `600px` ou proporção até `4/5` | Respiro `32px`, cantos `42px`, ornamentos laterais ocultos, ícones do botão menores e avisos compactos. |
| Mesa até `767px` | Cards em uma coluna, HUD mantém identidade e controles em duas regiões e a página pode rolar sobre o panorama fixo. |
| Ficha até `760px` | Grupos em coluna única. Cabeçalho quebra linhas por flex e os campos dentro de cada grupo ainda podem ocupar duas colunas. |
| Acima dos limites | Aplicam-se as grades e os valores fluidos. Tablet é verificado pelos mesmos limites, sem tema próprio. |

## Movimento, áudio e acessibilidade

| Elemento | Comportamento atual |
| --- | --- |
| Pergaminho | Oito estrelas em órbita de 30 s. Selo, brilhos e partículas têm ciclo de 10 s. Os loops pausam com a aba oculta ou ao entrar na mesa. Veja [animacao.md](animacao.md). |
| Entrada na mesa | Clipe de 8 s, com teto de 11,5 s para o vídeo. Corrida da Sylphie alterna a cada `.38s`. Pontos alternam em `1s`, com atrasos de `.15s` e `.30s`. O rasgo tem `.76s`. Não há botão de pular. |
| Panorama | Zoom de `1` a `1.05`, `30s` alternados. Cards têm transições de `.2s`. |
| Áudio | Trilha em `.19`, com pausa após fade em cinco passos de `60ms` antes do clipe. O efeito de lâmina toca em `.28` durante a revelação, seguido da trilha. A preferência de som fica no armazenamento local. Se áudio automático for bloqueado, o navegador tenta reproduzir o vídeo mudo. Uma falha encerra a transição. |
| Foco e leitura | Rótulos semânticos, `aria-pressed` para controles alternáveis, `role="status"` para feedback, `aria-hidden` no ornamento e indicadores de foco nos controles. A ficha usa nomes acessíveis independentes para atual e máximo. |
| Movimento reduzido | Na transição, o clipe e o rasgo são omitidos, e Sylphie e pontos ficam estáticos. O panorama e a elevação animada dos cards param. A órbita e as luzes do login pausam e retomam ao alterar a preferência do sistema. Com movimento reduzido, o botão **Animações e vídeo** permite ativar o movimento apenas na entrada, durante a sessão da aba. |
| Contraste | O CSS usa sobreposição escura para a mesa e estilos de foco. O projeto ainda não tem auditoria completa de contraste ou de WCAG. O seletor de arquivo usa parte da aparência e do idioma do navegador. |

Para telas novas, mantenha a linguagem de pergaminho no acesso e o azul
noturno após autenticar, com componentes existentes e rótulos no
catálogo. Preserve a ordem de tabulação e a rolagem natural. Documente
a proposta antes de introduzir um novo padrão de layout, fonte ou animação.
Valide também texto longo, campos vazios, teclado, contraste e preferências
do usuário. [Critérios WCAG 2.2](https://www.w3.org/TR/WCAG22/)

### Navegação da ficha e do Atlas
A barra compartilhada em src/APP/navegacao.js e navegacao.css usa azul-noite e ouro envelhecido. O seletor Mesa/Forja mantém o rascunho. O menu de opções reúne arquivos e recarga. As cidades exibem prévia por foco ou ponteiro e detalhes por toque, clique ou Enter. A cartografia mantém os polígonos para a base política sem o traçado dourado.
