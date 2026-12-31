# Atlas local

Use Docker com Compose v2 recente ou v5, porta 18446 livre e o frontend integrado na árvore de trabalho. O Dockerfile instala requirements-dev.txt no alvo testes. Não é necessário instalar Python ou k6 no host.

Na raiz do SITE_MUSHOKO execute

```bash
docker compose -f docker-compose.test.yml up -d --build --wait
curl -fsS http://127.0.0.1:18446/app/atlas
export ATLAS_TEST_URL=http://127.0.0.1:18446
```

Entre em http://127.0.0.1:18446/src/APP/ com uma conta de teste e abra http://127.0.0.1:18446/app/atlas/ no mesmo navegador. Use Campanha para criar uma partida. MySQL, MongoDB e campanhas usam volumes próprios. Use somente dados de teste.

Escolha o comando conforme o objetivo

```bash
src/ATLAS/tests/backend.sh test:unit
src/ATLAS/tests/backend.sh test:integration
src/ATLAS/tests/backend.sh test:security
src/ATLAS/tests/backend.sh test:suite
src/ATLAS/tests/backend.sh test:load
src/ATLAS/tests/backend.sh test:all
```

test:suite reúne os 13 testes Python, incluindo contrato OpenAPI e integração MySQL. test:load executa o k6 com 50 contas e grava campanhas no ambiente de teste. Evite carga durante partidas. test:all combina suíte e carga e pode falhar por latência. Consulte BE10.md.

Para parar preservando os dados use `docker compose -f docker-compose.test.yml stop`.
