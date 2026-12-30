# Especificação UI/UX — Hub Principal (Tema *Mushoku Tensei*)

Documento de referência para construção e refatoração do menu principal em conjunto com agentes de código/design.

---

## 1. Contexto e Objetivo

- **Tela 1 (Login — já aprovada):** Estética de *capa de grimório/pergaminho* (marfim, dourado fino, anéis celestiais, colagem em aquarela).
- **Tela 2 (Hub Principal — alvo desta spec):** Inverter a proporção de cor para criar clima de **aventura noturna/arcana**, mantendo a mesma identidade de molduras douradas finas e tipografia serifada elegante.
- **Identificação do Jogador:** `zap` é o **nome do jogador** (não um título genérico de página). Deve ser movido para uma **barra HUD superior** com avatar, nível, barras de HP/MP e controles de sistema (áudio/sair).

---

## 2. Sistema de Cores ("Grimório Noturno")

```css
:root {
  /* Fundos */
  --bg-deep: #0E1520;              /* Azul-noite profundo */
  --bg-card: rgba(20, 29, 43, 0.78);
  --bg-card-hover: rgba(28, 41, 61, 0.90);

  /* Molduras e Textos */
  --gold: #C9A255;                 /* Ouro envelhecido (elo com o login) */
  --gold-soft: rgba(201, 162, 85, 0.35);
  --text-main: #EFE5CF;            /* Marfim suave */
  --text-muted: #A9A292;           /* Pergaminho acinzentado */

  /* Color Coding Semântico por Card */
  --accent-ficha: #C9A255;         /* Dourado */
  --accent-itens: #D98A3C;         /* Âmbar */
  --accent-mapa: #4E8CC9;          /* Azul-safira */
  --accent-combate: #A63A3A;       /* Carmesim */
}
```

---

## 3. Fundo Panorâmico e Animação

- **Substituir os 2 GIFs laterais** por **1 fundo panorâmico único (16:9)** cobrindo 100% da viewport (`object-fit: cover`).
- **Camada de Overlay:** Aplicar degradê escuro sobre a imagem para garantir leitura impecável dos cards:
  ```css
  background: linear-gradient(
    180deg,
    rgba(10, 14, 22, 0.72) 0%,
    rgba(10, 14, 22, 0.58) 50%,
    rgba(10, 14, 22, 0.86) 100%
  );
  ```
- **Movimento Ambiente Leve:**
  - Preferir efeito *Ken Burns* (zoom lentíssimo em CSS: `scale(1)` para `scale(1.05)` em `25s–35s`).
  - Opcional: partículas douradas/brasas sutis em `<canvas>` ou CSS.
  - Se houver vídeo de fundo, usar **`<video autoplay loop muted playsinline>`** (MP4/WebM leve) em vez de `.gif`.
  - Respeitar `@media (prefers-reduced-motion: reduce)`.

### Direção de Arte para a Imagem Panorâmica (para o Astra ou Referência)
**O que funciona melhor:**
- Um **mirante/varanda de pedra ou guilda ao entardecer/noite**, olhando para um vale medieval com cidade iluminada ao longe, céu estrelado suave e lanternas quentes.
- **Composição limpa no centro** (baixo ruído visual onde os 4 cards vão ficar) e detalhes mais ricos nas bordas/horizonte.

**O que evitar:**
- Texto, legendas, barras pretas ou excesso de elementos brilhantes bem no meio da tela.
- Dois estilos conflitantes (ex.: um lado ciano estourado e outro cinza escuro).

**Prompt base para geração (se o Astra for criar):**
> *"Wide 16:9 panoramic digital painting, dark medieval fantasy RPG landscape inspired by watercolor and classic anime background art, quiet stone balcony overlooking a valley town with warm lantern lights under a deep twilight indigo starry sky, subtle ancient golden dust particles drifting in the air, calm open composition in the center for UI overlay, rich muted blues, deep slate shadows, warm amber highlights, no characters, no text, no watermark"*

---

## 4. Arquitetura da Tela (Layout)

```text
┌────────────────────────────────────────────────────────────────┐
│ [ LOGO / TÍTULO ]          [Avatar] zap | Nv.12 | HP/MP | 🔊 ⏻ │
├────────────────────────────────────────────────────────────────┤
│                                                                │
│   ┌───────────────────────────┐  ┌──────────────────────────┐  │
│   │  ⚔  ÁREA DE COMBATE       │  │  👤 FICHA DO JOGADOR     │  │
│   │  Arena, chefes e missões  │  │  Atributos e habilidades │  │
│   │  [ 2 desafios ativos ]    │  │  [ Classe: Espadachim ]  │  │
│   └───────────────────────────┘  └──────────────────────────┘  │
│   ┌───────────────────────────┐  ┌──────────────────────────┐  │
│   │  🧳 ITENS                 │  │  🗺  MAPA                │  │
│   │  Equipamentos e mochila   │  │  Continentes e cidades   │  │
│   │  [ 18 / 40 espaços ]      │  │  [ Local: Vila Buena ]   │  │
│   └───────────────────────────┘  └──────────────────────────┘  │
│                                                                │
│        "Continue sua jornada..." (ou log rápido / rodapé)      │
└────────────────────────────────────────────────────────────────┘
```

### Estrutura dos 4 Cards Principais
Cada card deve conter **3 camadas de informação** + feedback de interação:
1. **Cabeçalho:** Ícone temático + Título em destaque (`--text-main`).
2. **Micro-descrição:** 1 linha curta explicando o módulo (`--text-muted`).
3. **Selo de status:** Badge discreto com dado dinâmico do jogador (`zap`).
4. **Marca d'água sutil:** Ícone grande em baixa opacidade (`opacity: 0.05`–`0.08`) encostado no canto direito.
5. **Hover:** `backdrop-filter: blur(8px)`, `transform: translateY(-4px)`, borda e glow suave usando a variável `--accent-*` daquele card.

| Card | Cor de Destaque | Micro-descrição sugerida | Selo de status exemplo |
| :--- | :--- | :--- | :--- |
| **Ficha do jogador** | `--accent-ficha` (Dourado) | Atributos, perícias e classe | `Espadachim • Nv. 12` |
| **Itens** | `--accent-itens` (Âmbar) | Equipamentos, mochila e poções | `18 / 40 espaços` |
| **Mapa** | `--accent-mapa` (Azul-safira) | Continentes, rotas e cidades | `Local: Vila Buena` |
| **Área de combate** | `--accent-combate` (Carmesim) | Arena, chefes e missões diárias | `2 desafios ativos` |

---

## 5. Estratégia de Áudio e Transição

- **Transição Login → Hub:** Ao clicar em `Entrar`, executar o *fade-out* da trilha calma da tela de login junto com um efeito sonoro curto de corte de lâmina (0.6s–1.1s) e rasgo diagonal revelando o Hub em *Grimório Noturno*.
- **Áudio Ambiente:** Botão minimalista de Play/Mudo na HUD superior (respeitando bloqueio de autoplay dos navegadores), volume baixo (`0.15`–`0.25`).
- **Direitos Autorais:** Evitar hospedar `.mp3` protegido em site público; usar trilha *royalty-free* de fantasia medieval (harpa/piano/cordas) ou embed oficial.

---

## 6. Checklist para os Agentes

- [ ] Mover `zap` para a HUD superior com avatar, nível e barras de HP/MP.
- [ ] Remover os dois GIFs laterais da versão anterior.
- [ ] Aplicar a paleta **Grimório Noturno** com variáveis CSS em `:root`.
- [ ] Inserir fundo panorâmico 16:9 com overlay escuro e efeito *Ken Burns* lento.
- [ ] Construir os 4 cards com *color coding*, micro-descrição, badge dinâmico, marca d'água e hover com `backdrop-filter`.
- [ ] Garantir responsividade: grade 2×2 no desktop, coluna única em telas menores (`< 768px`).
- [ ] Adicionar `@media (prefers-reduced-motion: reduce)` pausando animações de fundo.