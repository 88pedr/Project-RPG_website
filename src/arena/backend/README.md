# Arena — núcleo isolado

O módulo ainda não está montado no site. Na futura integração, incluir a raiz
do projeto no caminho Python para src.arena e manter os imports do site para
sessao e ATLAS. Executar MySQL(get_db_connection).install() no ciclo de vida
e incluir site_router(get_db_connection, arena_engine, origem, hp='hidden').
A origem deve ser exata, com esquema e porta, sem barra final.
Executar em um processo. Salas, locks e tickets vivem nesse processo.
Usar HTTPS/WSS fora do desenvolvimento local.

POST /app/arena/encounters?campaign_id=UUID cria encontro em preparação.
Analisar imagem com uma das rotas de CONTRACT.md. Aplicar com PUT map/apply
e revisão zero antes de conectar o socket. GET history lista rolagens autorizadas.
O modo de HP inimigo é argumento de montagem. Em VIEW_AS a conexão recebe
a perspectiva filtrada. Um mestre continua mestre em suas próprias requisições REST.
Sem binding, movimento e AoE falham fechados e o mapa do jogador fica escuro.
A política de movimento é do token e stamina mantém o ID da ficha.

Limites atuais de upload: 12 MiB, 8192 px por eixo, 16 milhões de pixels,
JPEG/PNG/WebP estático. Auto-Grid estima período quadrado de 12 a 512 px com
ao menos três ciclos. Confiança heurística, sem calibração estatística em mapas
de produção. Originais privados em MEDIUMBLOB. WebP gerado sob demanda.
O estado, revisões por perspectiva, IDs já aplicados e histórico ficam em uma
linha JSON com atualização condicional. Dimensionar max_allowed_packet e
arquivamento de históricos antes de uso prolongado. Undo retém 20 estados.
Revisões projetadas avançam quando a perspectiva observada muda. Ao reconectar
o snapshot é completo. Cada encontro guarda no JSON MySQL os polígonos observados
nos snapshots, separados por campanha, usuário, perspectiva, mapa e recorte.
A visão do jogador combina seus tokens. VIEW_AS do mestre mantém memória
independente por token. A memória não concede visão atual de tokens ou eventos.
As coordenadas são arredondadas a seis casas de pixel para deduplicar polígonos
após a leitura do JSON. Polígonos distintos aumentam o tamanho da linha.
Undo não apaga o território já visto.

## Testes

Na raiz com dependências disponíveis, executar
`python -B -m pytest --import-mode=importlib -p no:cacheprovider src/arena`.
O teste nativo espera target/debug/libarena_engine.so com feature python.
ARENA_MYSQL_TEST=1 usa o Python do serviço site e tabelas TEMPORARY restritas
à conexão. Não instala o schema permanente. ARENA_ISOLATED=1 requer mysql.connector e
/usr/sbin/mysqld local. Cria uma instância temporária sem TCP, usa quatro
conexões via socket Unix e remove os dados ao concluir.
Comando usado neste ambiente para reutilizar os pacotes já instalados:

```bash
ARENA_ISOLATED=1 ARENA_MYSQL_TEST=1 .venv/bin/python -B -c 'import sys;sys.path.append("/home/pedro_peixoto/Documents/anaconda3/lib/python3.14/site-packages");sys.path.append("/home/pedro_peixoto/.local/lib/python3.13/site-packages");import pytest;sys.exit(pytest.main(["-q","-p","no:cacheprovider","--import-mode=importlib","src/arena"]))'
```

A autenticação dos testes HTTP/WS usa injeção de identidade. A montagem real,
handshake Uvicorn, revogação de sessões do site e testes de carga ficam para
integração. Não há escrita na Ficha, alteração de Docker nem fórmula de movimento.

## Revisão 04B

A chave de exploração inclui `public-light-v2`. Registros sem essa marca
permanecem no JSON, mas não são enviados. Sem proveniência dos polígonos,
a exploração anterior começa vazia até o jogador revisitar o território.
Não copiar chaves antigas automaticamente. O mestre fora de VIEW_AS mantém
o estado integral. Em VIEW_AS só são aceitos observadores públicos.

Usar o binding PyO3 da etapa 04A. O Rust decide allowed e calcula remaining_m.
O backend valida as distâncias finitas e não negativas e registra o custo
sem arredondamento. Para repetir apenas os testes corretivos, definir
`PYTEST_ADDOPTS="-k test_authority"` no comando acima.
