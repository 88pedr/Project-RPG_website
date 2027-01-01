# PRD · SITE_MUSHOKO

**Versão inicial sujeita à revisão do Pedro** · 28/12/2026

[Arquitetura](arquiteture.md) · [Design](design.md) · [Tarefas](task.md) · [Memória](memory.md) · [Regras](rule.md)

## Visão e hipótese de público

O SITE_MUSHOKO é um site de apoio a RPG de fantasia, inspirado em Mushoku
Tensei. O MVP conecta uma entrada temática a uma mesa digital, onde
cada jogador prepara e consulta sua ficha. A interface começa como
pergaminho e passa para uma paisagem escura na mesa.

**Problema a resolver** · Uma ficha distribuída entre arquivos, anotações
e imagens dificulta retomar o personagem e encontrar os campos durante a
mesa. O MVP reúne esses dados em uma conta com acesso recuperável.

**Público inicial proposto** · Pedro e jogadores convidados para testar
a mesa em português brasileiro, em desktop ou celular. É uma hipótese de
produto. Idade, volume esperado, papel do mestre e abertura ao público
ainda precisam de validação.

**Proposta de valor** · Entrar, localizar a ficha, atualizar atributos,
maestrias e história, associar uma foto e reencontrar tudo na sessão
seguinte. O proprietário pode revisar os textos do catálogo sem
recompilar o site.

## Jornada existente

```mermaid
flowchart LR
    A["Tela de acesso"] -->|Primeira visita| B["Criar conta"]
    A -->|Esqueceu a senha| C["Receber código e redefinir"]
    B --> A
    C --> A
    A -->|Login aceito| D["Transição com Eris e Sylphie"]
    D --> E["Mesa de aventura"]
    E --> F["Editar e salvar ficha"]
    F --> G["Enviar ou substituir foto"]
    G --> E
    F --> E
    E -->|Sair| A
```

## Escopo validado do MVP

| Requisito funcional | Comportamento disponível |
| --- | --- |
| RF-01 Conta | Cadastro por e-mail, nome e senha. Login, saída e sessão de conta. |
| RF-02 Recuperação | Formulários para solicitar, validar código e escolher senha nova. O ambiente de teste recebe o e-mail no Mailpit. |
| RF-03 Entrada temática | Clipe da Eris com áudio original, indicador da Sylphie e revelação da mesa. Entrada automática após o clipe ou se houver falha. |
| RF-04 Mesa | HUD com nome, nível inicial zero e miniatura. Áudio e saída em controles separados. O card Ficha abre sua página. Combate, Itens e Mapa exibem descrições. |
| RF-05 Ficha | Oito grupos editáveis com nome ligado à conta, maestrias em **Sem rank**, PV e PM em `0/0`, outros campos inicialmente vazios. |
| RF-06 Foto | Upload e substituição de JPEG, PNG ou WebP estático. O retrato volta a aparecer após sair e entrar. |
| RF-07 Textos | Catálogo `pt-BR` editável no MongoDB. Interface usa API, cache ou JSON inicial conforme disponibilidade. |

**Limite do escopo atual** · A ficha registra informações. Progressão de
nível, inventário transacional, navegação pelo mapa e mecânica de
combate ainda dependem de especificação. O Compose é de teste local.

## Requisitos não funcionais e critérios de sucesso

Os critérios abaixo são metas de validação do MVP. Uma rodada de testes
aprovada serve como evidência daquela configuração e versão.

| Requisito | Critério de aceite |
| --- | --- |
| RNF-01 Privacidade | Duas contas de teste acessam apenas a própria ficha e a própria foto. Logout e troca de senha invalidam as sessões aplicáveis. |
| RNF-02 Persistência | Fechar a sessão e entrar de novo preserva nome, campos e foto. Uma migração em cópia descartável preserva conta anterior. |
| RNF-03 Continuidade | Indisponibilidade do vídeo abre a mesa. Falha do catálogo mantém textos por cache ou JSON. Bloqueio de áudio não impede acesso. |
| RNF-04 Uso em desktop e celular | As ações principais cabem na largura disponível, têm foco visível e podem ser executadas com teclado. O clipe é omitido quando o dispositivo pede movimento reduzido. |
| RNF-05 Operação | Um Compose local isolado sobe MySQL, MongoDB, Mailpit e site. Uma edição do catálogo aparece após recarregar e é preservada ao reiniciar. |
| RNF-06 Conteúdo | A mesa identifica dados reais da conta e começa com recursos coerentes. Itens demonstrativos não aparecem como progresso já alcançado. |

Uma sessão de aceite termina quando um jogador de teste cria a conta,
entra, salva ficha e foto, sai, reencontra os dados e recupera a senha.
O operador consegue revisar um rótulo pelo catálogo. A evidência deve
registrar ambiente, resolução e cenários executados.

## Intenções conhecidas e sugestões

| Estado | Direção |
| --- | --- |
| Intenção registrada do Pedro | Documentação como fonte de orientação dos agentes, textos centralizados, interface modular e identidade visual consistente. |
| A definir com Pedro | Regras do primeiro módulo jogável, papel do mestre, relação entre conta e quantidade de personagens, distribuição das mídias e destino de publicação. |
| Sugestões futuras | Evoluir um card por vez, escolher campos estruturados quando houver regra de jogo, testar critérios de mesa com jogadores convidados e decidir exportação da ficha. |

## Questões para a revisão do Pedro

1. O site atende primeiro o jogador individual, o mestre ou os dois?
2. Uma conta continuará associada a um personagem? Quando entram campanhas?
3. Qual módulo deve ser jogável primeiro e qual regra comprova sua utilidade?
4. Haverá publicação? Quais mídias e condições de uso serão autorizadas?
5. Quais campos da ficha precisam de cálculo, automação ou visibilidade compartilhada?
6. Quais critérios de acessibilidade, navegadores e dispositivos compõem o aceite?
