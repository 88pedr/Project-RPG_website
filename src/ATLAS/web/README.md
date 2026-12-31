# Atlas mundial

Sirva esta pasta em /app/atlas/web/ com a barra final. A página nessa rota
confere WorldGeometry em GET /app/atlas antes de ativar os controles.
Para visualizar isoladamente, sirva a pasta com python3 -m http.server
8000 --bind 127.0.0.1 e acesse http://127.0.0.1:8000/ com a geometria local.

O SVG usa 100 divisões por eixo e posições ilustrativas. MapViewport guarda
center.x e center.y normalizados e zoom relativo ao enquadramento. Não há
inércia ou transições, inclusive com redução de movimento habilitada.

Na raiz, com os contratos BE-01 e Playwright disponíveis, rode
node src/ATLAS/tests/camera.cjs. CHROME pode indicar o executável local.
A medição conta callbacks de requestAnimationFrame em Chromium sem janela.
