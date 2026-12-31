# Testes locais do Atlas

Use Node.js 22 ou 24, npm 11, Chromium, Docker com Compose v2 e a
árvore integrada com o backend, docker-compose.test.yml e o catálogo.
O frontend é JavaScript nativo servido pelo FastAPI. Não há dev server separado.

## Preparar uma vez

```bash
cd "/home/pedro_peixoto/Área de trabalho/projetos/SITE_MUSHOKO"
npm ci --ignore-scripts --no-audit --no-fund
docker compose -f docker-compose.test.yml up -d --build --wait atlas6api
```

## Executar em um novo shell

```bash
cd "/home/pedro_peixoto/Área de trabalho/projetos/SITE_MUSHOKO"
export ATLAS_TEST_URL=http://127.0.0.1:18446
export CHROME=/home/pedro_peixoto/.cache/ms-playwright/chromium_headless_shell-1254/chrome-headless-shell-linux64/chrome-headless-shell
export CHROME_PATH="$CHROME"
curl -fsS "$ATLAS_TEST_URL/app/atlas"
npm run test:e2e
npm run test:a11y
npm run test:perf
```

Entre ou cadastre uma conta fictícia no [site de teste](http://127.0.0.1:18446/src/APP/). Acesse [Atlas local](http://127.0.0.1:18446/app/atlas/). O navegador
precisa de sessão da mesma origem para as ações de campanha. A porta 8080
pertence à instância de uso normal. Nunca use a base de uso normal no M5.

Em outra máquina, na ausência do executável acima, instale o Chromium do
Playwright e indique o binário para Playwright e Lighthouse CI.

```bash
npx --no-install playwright install chromium
export CHROME="$(node -p "require('playwright').chromium.executablePath()")"
export CHROME_PATH="$CHROME"
```

## Suítes

- `npm run test:e2e` executa M5 contra a API, depois câmera e camadas com
  respostas simuladas. Cada M5 cria duas contas e duas campanhas na base
  de teste. Para executar apenas M5, use `node src/ATLAS/tests/m5.cjs`.
- `npm run test:a11y` verifica seis estados via axe-core e teclado. Os painéis
  autenticados são auditados no M5. Revise itens incompletos manualmente.
- `npm run test:perf` mede a página em três execuções desktop do Lighthouse
  CI, gera arquivos em `.lighthouseci/` e verifica a câmera e o catálogo.
  FCP abaixo de 1,5 s, TTI abaixo de 3 s, p95 abaixo de 50 ms e cadência
  de pelo menos 60 Hz são exigidos. A câmera pode reprovar. Evite carga
  concorrente, inclusive k6.
- `npm run test:all` encadeia as três suítes e para na primeira falha.

Após mudanças no código servido, repita o comando Compose com --build.
Para encerrar os serviços preservando os volumes de teste, use
`docker compose -f docker-compose.test.yml stop`.
