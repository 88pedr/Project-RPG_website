# Arena v1

Fonte normativa dos tipos em protocol.py. Gerar na raiz com
`.venv/bin/python -B -m src.arena.schemas.protocol` e verificar com
`.venv/bin/python -B -m unittest src.arena.schemas.test_contract`.
ws_protocol.json descreve a estrutura Draft 2020-12. O servidor também executa
validadores cruzados Pydantic, autorização e validação espacial Rust. JSON Schema
sozinho não compara totais, âncoras, referências ou coordenadas entre campos.
examples.json tem mensagens independentes. Os contraexemplos tentam inserir role.

## Transporte e autoridade

GET /app/arena/ws/{encounter_id} com upgrade, origem exata e cookie existente.
Validar sessão antes de aceitar, na reconexão e nas mutações. Revalidar acesso
antes de distribuir eventos. Revogação encerra a conexão. Resolver campaign_id
pelo encontro persistido e papel via membership do Atlas. Nunca aceitar papel do
cliente. Rejeitar divergência entre rota e envelope. Limitar corpo, frequência
e filas. Socket lento deve ressincronizar. Um processo Uvicorn inicialmente.

Envelope obrigatório type, encounter_id, payload. payload contém version=1,
event_id opaco único, revision inteira e data tipada. IDs opacos em ASCII.
Uma conexão por encontro recebe primeiro STATE_SNAPSHOT. Comandos mutáveis usam
a revisão esperada da perspectiva. Serializar por encontro em transação MySQL.
Manter internamente uma revisão global e externamente revisão monotônica por
perspectiva autorizada. Incrementar uma vez por alteração visível, sem lacunas
causadas por ações secretas. Rejeitar comandos obsoletos que afetem o estado
visível com ERROR STALE. Repetição do mesmo ID por encontro e usuário retorna
o resultado autorizado sem reaplicar. Conteúdo diferente com mesmo ID é INVALID.

O servidor confirma mutações com STATE_SNAPSHOT projetado e ID correlacionado.
Eventos efêmeros e rolagens usam a revisão atual, sem incrementá-la. Entrega FIFO
por conexão. Após desconexão, lacuna, mudança de perspectiva ou RESYNC enviar
snapshot completo, descartar cache anterior e nunca reaplicar movimento às cegas.
ERROR só ao solicitante, sem detalhes internos. Versão incompatível fecha com 1002.
Comandos não autorizados retornam FORBIDDEN sem confirmar existência de objetos.

## Permissões

Todas as ações exigem participação na campanha. Mestre corresponde a gm,
jogador a player. Próprio significa controlador atribuído pelo servidor.
A coluna jogador é a política inicial conservadora.

| Evento ou operação | Mestre | Jogador |
|---|---|---|
| STATE_SNAPSHOT, ERROR, DICE_ROLL_3D | Só recebe | Só recebe projeção |
| RESYNC | Sim | Sim |
| VIEW_AS | Token existente ou null para sair | Não |
| Upload, análise, aplicação, MAP_CONFIG_UPDATE | Sim | Não |
| Leitura de mapa aplicado | Sim | Somente derivado permitido |
| TOKEN_CREATE, LAYER_UPDATE, WALL_OR_LIGHT_UPDATE | Sim | Não |
| TOKEN_MOVE | Qualquer válido | Próprio, em turno e dentro do orçamento |
| TOKEN_UPDATE_VITALS, TOKEN_CONDITION_UPDATE | Sim | Não |
| TURN_SET_INITIATIVE, TURN_NEXT, UNDO | Sim | Não |
| DICE_REQUEST | Pública ou secreta | Pública |
| PING_MAP, AOE_TEMPLATE_PREVIEW | Sim | Apenas área permitida |
| GM_FOCUS_CAMERA | Sim | Só recebe em área autorizada |

Servidor envia PING_MAP, GM_FOCUS_CAMERA e AOE_TEMPLATE_PREVIEW após validar.
VIEW_AS usa linha de visão do token e direitos de jogador, inclusive para o mestre.
Aplicar projeção antes de serializar snapshots, eventos, erros, histórico e mídia.
Excluir gm_only, gm_notes, tokens invisíveis, metadados privados, referências
ocultas, luzes vinculadas e iniciativa secreta. Reindexar turno visível.
Nunca distribuir original com segredos sob névoa. Exploração separada por campanha,
encontro e perspectiva. Em inimigos retirar ficha, controlador, recursos privados
e favoritos. Guardar valores exatos internamente. hidden omite HP, bar_only
envia somente hp_ratio entre 0 e 1, descriptive somente hp_description,
exact permite resources.hp. Emitir secret_gm apenas ao mestre fora de VIEW_AS.

TURN_SET_INITIATIVE recebe fila já ordenada, desempate pela ordem enviada.
TURN_NEXT expira condições do token que terminou, remove as que chegariam a
zero, incrementa rodada ao voltar ao índice 0 e reinicia gasto do próximo.
Fila vazia rejeita avanço. UNDO restaura o estado anterior à última mutação,
até 20 por encontro, com nova revisão. Não restaura permissões, sessões ou
rolagens, nem apaga auditoria. Preservar versões de mapas referenciadas.
DICE_REQUEST representa NdF±K normalizado, 1 a 100 dados por pedido.
Servidor sorteia com secrets e gera physics_seed independente de 128 bits
hexadecimais por evento. A animação termina nas faces recebidas.

## REST e mapas

Prefixo das rotas relativas /app/arena/encounters/{encounter_id}. GET retorna EncounterState
projetado com revisão. POST /app/arena/encounters recebe campaign_id e
MapConfig autorizado ou cria encontro em preparação sem snapshot até aplicar mapa.
POST /map/upload recebe bytes PNG, JPEG ou WebP, retorna 201 com map_id opaco,
width e height. Conferir assinatura, dimensões, tamanho e decodificação antes de
processar. Orientação EXIF normalizada uma vez. Original privado imutável.

### Análise direta v1

| Rota absoluta | Autenticação |
|---|---|
| POST /api/arena/{encounter_id}/map/analyze | Authorization: Bearer com ticket exclusivo de análise |
| POST /app/arena/encounters/{encounter_id}/map/analyze | Cookie de sessão do site |

O endereço aprovado /api recebe diretamente a imagem. O painel usa o alias
/app com a mesma operação e resposta, pois o navegador restringe o cookie a
/app. Sem redirecionamento ou ampliação do caminho do cookie.

Para o endereço /api, o mestre solicita POST /map/analyze-ticket sob o prefixo
relativo autenticado com verificação de origem. Resposta 200 JSON
`{"ticket":"<opaco>","expires_in":60}`, Cache-Control private, no-store.
Ticket aleatório de uso único vinculado à sessão, campanha, encontro e ação.
Consumir atomicamente e revalidar sessão e papel de mestre antes do processamento.
Nunca aceitar o ticket por URL nem gravá-lo em logs. Ausente, expirado ou
reutilizado resulta em 401. Exigir origem do site nas chamadas de navegador.
Ambas as rotas recusam jogador e acesso entre campanhas com 403.

Corpo obrigatório nas duas rotas e no upload separado: bytes de uma imagem,
Content-Type image/png, image/jpeg ou image/webp. MapImage representa header
e corpo no adaptador Python. Não enviar objeto JSON, base64 ou multipart.
JSON contendo apenas map_id recebe 415. Corpo vazio ou imagem inválida recebe
422. Limitar bytes durante leitura e pixels antes da decodificação completa.
Reutilizar a mesma validação e armazenamento privado do upload. O upload
prévio é opcional. A análise guarda o original, sem trocar o mapa ativo.
Retornar 200 application/json, Cache-Control private, no-store, com MapAnalysis.
Exemplo de resposta para uma imagem de 640 por 320 pixels:

```json
{"map_id":"forest","width":640,"height":320,"confidence":0.9,
 "cell_size_px":64,"offset_x":32,"offset_y":32,"cols":10,"rows":5,
 "suggested_crop_box":{"left":0,"top":0,"right":640,"bottom":320}}
```

Usar o map_id retornado em MapConfig no PUT /map/apply. Revalidar o vínculo
ao encontro. Medir largura, altura e recorte na imagem orientada.
Sem grade confiável retornar confiança baixa, tamanho e recorte nulos, contagens
zero e offsets zero. Nunca aplicar sugestão automaticamente. Detecção inicial
quadrada, calibração hexagonal manual. PUT /map/apply recebe envelope
MAP_CONFIG_UPDATE com revisão e valida posse, limites e área positiva.
Gera derivado otimizado privado, retorna STATE_SNAPSHOT. GET /map/render
retorna image/webp autorizado e Cache-Control private, no-store.
401 sessão, 403 permissão, 404 ausente, 409 revisão, 413 tamanho, 415 formato,
422 geometria ou contrato inválido. Nenhuma rota está implementada nesta etapa.

## Motor compartilhado

Bindings WASM e PyO3 expõem as mesmas funções puras com entrada e saída JSON
UTF-8, números finitos f64 e versão 1. Erro comum { "error": "INVALID" }.
WASM antecipa interação só com dados permitidos. PyO3 recalcula com estado real.

- Point em pixels da imagem original orientada, origem superior esquerda, x à
  direita e y para baixo. Box semiaberto. Tela aplica (ponto − origem do corte)
  vezes zoom mais translação. Offsets assinados definem centro da célula (0,0).
- snap(grid, point) → {q,r,center}. Quadrada usa lado cell_size_px. Hexágono
  com ponta para cima usa distância entre centros vizinhos s=cell_size_px.
  Centro axial = offset + s·(q+r/2, √3·r/2). Empates pelo menor par (q,r).
- movement(state, move) → {allowed,distance_m,cost_m,remaining_m}. Da posição
  central, seguir waypoints na ordem. Distância euclidiana por segmento vezes
  meters_per_cell/s, diagonal quadrada √2. Somar trechos internos a polígonos
  simples com maior multiplicador aplicável, sem empilhar. Validar caminho
  varrido da base de tamanho 1, 2 ou 3 células, limites e colisões. Porta aberta
  libera passagem, luz e visão. Demais segmentos respeitam flags independentes.
  Limites totais movement_m e dash_m configuráveis, descontar spent_m. Null
  indica regra ausente, pedir definição ao mestre antes de autorizar movimento.
- visibility(state, token_id) → {visible,dim,explored,token_ids}. As três áreas
  são listas de Polygon. Intersectar alcance, luz ambiente e oclusão. bright_m
  e dim_m são raios totais a partir do centro fixo ou token. Penumbra começa
  após bright_m. Memória acumulada não revela posições atuais. Atlas fornece
  location_id, clima opcional, ambiente configurado pelo mestre quando ausente.
- aoe(state, template) → {token_ids}. IDs ordenados, centro na borda incluso.
  Ângulo horário a partir de +x. range_m é raio de círculo/esfera projetada,
  alcance de cone ou linha, lado do quadrado centrado. Linha usa largura total,
  cone usa abertura total. Filtrar resposta por visibilidade.

## Ficha e decisões abertas

Resolver character_id estável pelo servidor. Nunca usar o alias me como chave
global. Importar portrait_id autorizado, favoritos por ID e recursos por chave
do ruleset, inclusive hp, mana e stamina (Touki). NPC pode não ter ficha.
Recomenda-se copiar revisão e recursos no início e reconciliar no fim apenas
com confirmação e controle de concorrência. Decisão pendente, sem escrita
automática. Fórmula de deslocamento pendente, sem valor oficial presumido.
A inclusão de websockets no Docker também aguarda autorização específica.
