# Atlas mundial

Sirva esta pasta em /app/atlas/ com a barra final. A página nessa rota
confere WorldGeometry em GET /app/atlas antes de ativar os controles.
Para visualizar isoladamente, sirva a pasta com python3 -m http.server
8000 --bind 127.0.0.1 e acesse http://127.0.0.1:8000/ com a geometria local.

O SVG usa o mapa original de 1500 × 1020. MapViewport guarda
center.x e center.y normalizados e zoom relativo ao enquadramento. Não há
inércia ou transições, inclusive com redução de movimento habilitada.

Na raiz, com os contratos BE-01 e Playwright disponíveis, rode
node src/ATLAS/tests/camera.cjs. CHROME pode indicar o executável local.
A medição conta callbacks de requestAnimationFrame em Chromium sem janela.

## Continentes e catálogo

Os cinco enquadramentos usam limites provisórios. O seletor
permanece disponível se a consulta falhar. A integração usa
GET /app/atlas/catalog com CanonicalIndex, categoria opcional em category
e exclusão de entradas deprecated.
O teste camera.cjs simula 3.312 localidades e mede a filtragem síncrona.

## Cards

Após atualizar BE-02, execute python3 src/ATLAS/build_cards.py na raiz.
O índice público cards.json complementa as localidades com personagens,
territórios, capítulos e momentos. Momentos usam o título do capítulo
associado quando disponível. Campos ausentes aparecem como Sem informação.
Abra /app/atlas/?campaign_id=UUID para consultar detalhes com sessão.
O servidor filtra master_notes em GET /app/atlas/catalog/{id}.
Fechar o diálogo descarta seus campos. Escape também fecha o card.

## Camadas e mapas

Em Camadas, marque cada camada visível e ajuste sua ordem numérica.
Números maiores ficam à frente. A ordem e a visibilidade da base são
locais à tela. A opção política acrescenta os polígonos territoriais
ao mapa com recorte pela máscara terrestre. Execute build_cards.py após alterar o catálogo para
regenerar territories.json.
O histórico em /app/atlas/campaigns/{id}/party/history desenha a rota.
O teste camera.cjs verifica os seis controles, ordem e desvio após pan e zoom.

## Campanha, grupo e pins

Com sessão ativa, abra Campanha e crie uma campanha. Adicione a conta
de um jogador por e-mail e compartilhe o endereço da página. Atualizar
consulta novamente o estado da mesa. O histórico exibe o identificador
do mestre somente quando o servidor o fornece.

Para mover o grupo, selecione uma localidade ou informe X e Y entre 0 e 1.
Desvincular mantém a posição. Novo pin inicia a escolha do ponto no mapa.
Arraste para reposicionar. Abra o marcador ou a lista da campanha para
consultar, editar ou excluir. A prévia aceita **negrito**, *itálico* e
`código` sem interpretar HTML. O modo Jogador exige o ID de uma conta
participante. Os filtros da campanha afetam a lista e o mapa.

Execute node src/ATLAS/tests/m5.cjs somente em instância descartável com
ATLAS_TEST_URL apontando para uma origem local como http://127.0.0.1:18764.
O teste cria duas contas e duas campanhas no servidor informado.

## FE-10 · Verificação do frontend

No editor de pins, Enter em Novo pin abre as coordenadas do centro da
câmera. X e Y permitem posicionar ou mover sem arrastar. Use Tab e
Shift+Tab entre controles e Escape para fechar.

Use o servidor descartável do M5. Na raiz do projeto, com Playwright,
axe-core e Lighthouse CI disponíveis no ambiente de testes, execute

```bash
export ATLAS_TEST_URL=http://127.0.0.1:18764
node src/ATLAS/tests/m5.cjs
node src/ATLAS/tests/camera.cjs
node src/ATLAS/tests/fe10.cjs
lhci collect --config=src/ATLAS/tests/lighthouserc.cjs
lhci assert --config=src/ATLAS/tests/lighthouserc.cjs
```

O teste fe10 mede 300 intervalos de animação com pan e zoom, 100
filtragens locais com cálculo de layout e o gzip por arquivo. Execute
sem outras cargas sempre que possível. A taxa de callbacks é um indicador
de cadência e não mede a apresentação física de cada quadro. O teste de
teclado e a árvore de acessibilidade complementam o axe. Ainda é necessária
a revisão com leitor de tela e dos itens classificados como incompletos.


## Origem da cartografia

[Arquivos originais de Gabriel Alves](https://github.com/ynixt/mushoku-tensei-world-atlas/tree/01528b5bb957630a11500d0f3089af559c9df64f/src/assets)
com [licença MIT](LICENSE-atlas.txt). O mapa WebP e a máscara PNG têm a
mesma resolução do mundo. O SVG ajusta a escala sem cortar ou esticar.
