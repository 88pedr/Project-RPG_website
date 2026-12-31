# Atlas mundial

Sirva esta pasta em /app/atlas/ com a barra final. A página nessa rota
confere WorldGeometry em GET /app/atlas antes de ativar os controles.
Para visualizar isoladamente, sirva a pasta com python3 -m http.server
8000 --bind 127.0.0.1 e acesse http://127.0.0.1:8000/ com a geometria local.

O SVG usa 100 divisões por eixo e posições ilustrativas. MapViewport guarda
center.x e center.y normalizados e zoom relativo ao enquadramento. Não há
inércia ou transições, inclusive com redução de movimento habilitada.

Na raiz, com os contratos BE-01 e Playwright disponíveis, rode
node src/ATLAS/tests/camera.cjs. CHROME pode indicar o executável local.
A medição conta callbacks de requestAnimationFrame em Chromium sem janela.

## Continentes e catálogo

Os cinco enquadramentos usam limites provisórios da grade. O seletor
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
ao fundo sintético. Execute build_cards.py após alterar o catálogo para
regenerar territories.json. A vista geográfica conserva a grade provisória.
O histórico em /app/atlas/campaigns/{id}/party/history desenha a rota.
O teste camera.cjs verifica os seis controles, ordem e desvio após pan e zoom.
