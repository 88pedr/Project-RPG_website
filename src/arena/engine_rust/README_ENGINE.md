# Motor da Arena v1

Use o diretório `src/arena/engine_rust`. Requer Rust 1.90, alvo wasm32-unknown-unknown,
wasm-bindgen CLI 0.2.105, Python 3.11+ e Node. Para repetir neste checkout Linux,
as ferramentas isoladas ficam em target/local (não versionado). Se já houver
toolchain configurado, dispense os três exports.

```bash
export CARGO_HOME="$PWD/target/local/.cargo"
export RUSTUP_HOME="$PWD/target/local/.rustup"
export PATH="$CARGO_HOME/bin:$PWD/target/local:$PATH"
cargo test --locked
cargo build --locked --features python
cargo build --locked --features wasm --target wasm32-unknown-unknown
wasm-bindgen --target nodejs --out-dir target/node target/wasm32-unknown-unknown/debug/arena_engine.wasm
wasm-bindgen --target web --out-dir target/web target/wasm32-unknown-unknown/debug/arena_engine.wasm
python3 -B tests/bindings.py
cd ../dice3d
npm ci --ignore-scripts
node --test test.mjs
node browser.mjs
```

O teste de navegador usa Playwright do projeto. Defina CHROME com o caminho
do executável quando a revisão de Chromium instalada for diferente da padrão.
O diretório target é descartável, inclusive o toolchain local. Não servir target
inteiro. Na integração servir somente o JS e o WASM de target/web, com MIME
application/wasm para o binário, e permitir compilação WASM na política da Arena.

## Bindings

Cada função recebe duas strings JSON e retorna uma string JSON. Valide o estado
e os comandos com os schemas v1 antes da chamada. INVALID deve interromper a
operação. A autorização e a projeção por destinatário pertencem ao servidor.

```python
# A partir de src/arena/engine_rust, em Linux
import importlib.util, json
spec = importlib.util.spec_from_file_location("arena_engine", "target/debug/libarena_engine.so")
engine = importlib.util.module_from_spec(spec)
spec.loader.exec_module(engine)
grid = {"cell_size_px":64, "meters_per_cell":1}
print(json.loads(engine.snap(json.dumps(grid), '{"x":64,"y":64}')))
```

```js
// Módulo ao lado dos arquivos gerados em target/web
import init, * as engine from './arena_engine.js'
await init()
const grid = {kind:'square',cell_size_px:64,meters_per_cell:1}
const state = {campaign_id:'c',map:{map_id:'m',grid},layers:[],tokens:[
  {id:'a',name:'A',center:{x:64,y:64},vision_m:6,movement_m:3,dash_m:6}
]}
function call(fn,a,b){
  const result=JSON.parse(fn(JSON.stringify(a),JSON.stringify(b)))
  if(result.error) throw Error(result.error)
  return result
}
const target=call(engine.snap,grid,{x:120,y:65}).center
const move=call(engine.movement,state,{token_id:'a',waypoints:[target],dash:false})
const vision=call(engine.visibility,state,'a')
const hits=call(engine.aoe,state,{shape:'circle',origin:target,direction_deg:0,range_m:2})
```

- snap usa coordenadas originais, offsets de centros e hexágonos com ponta
  para cima. O consumidor aplica o snap antes de enviar os waypoints.
- movement usa a base circular de diâmetro size × cell_size_px. Contato com
  parede bloqueia. O custo integra os intervalos do caminho do centro pelo
  maior multiplicador. status indica Normal, Dash, OutOfRange ou Blocked.
  Para confirmar, consulte allowed. remaining_m usa o orçamento solicitado.
  Sem movimento definido, allowed é falso. Sem crop_box, o contrato não traz
  largura/altura, portanto envie a caixa da imagem completa para limitar o mapa.
- Porta aberta ignora bloqueios. Para janela ou barreira use blocks_vision,
  blocks_light e blocks_movement de modo independente.
- visibility aceita um ID ou uma lista de IDs previamente autorizados. Use uma
  perspectiva por vez para acumular explored. Renderize dim antes de visible,
  compondo os polígonos de cada conjunto por união. Em ambiente 0 só fontes
  iluminam, entre 0 e 1 há penumbra ambiente e em 1 há luz plena. A máscara
  usa 96 direções mais raios nos extremos dos obstáculos. Os IDs usam segmentos
  diretos. Memória elimina polígonos idênticos, sem compactação espacial.
- aoe opera no estado projetado e ordena os IDs. Esfera projetada usa circle.
  O quadrado gira com direction_deg. A origem é inclusiva. Não repassar IDs
  de estado privado aos clientes.

## Dados

Importe overlay.js como módulo e resolva o especificador three com um import map
local apontando para three.module.js, com three.core.js ao lado. O host deve ter
posição relativa e dimensões definidas. O chamador controla a fila, a autorização
e a apresentação textual acessível do total mesmo se WebGL2 estiver indisponível.

```js
import {play} from './overlay.js'
const event = {type:'DICE_ROLL_3D',encounter_id:'e',payload:{
  version:1,event_id:'roll1',revision:0,data:{
    faces:100,count:1,results:[100],modifier:0,total:100,
    physics_seed:'0123456789abcdef0123456789abcdef',skin:'mana',secret_gm:false
  }
}}
const total=await play(document.body,event,{duration:950,hold:2400,fade:320,elapsed:0})
```

Tempos em ms. elapsed compensa atraso conhecido pelo chamador. O protocolo
não inclui relógio comum. A mesma semente e o mesmo progresso dão a mesma pose.
Trata-se de animação paramétrica com quaternions e saltos, sem simulação de
colisão entre dados. d100 usa dezenas e unidades, 00 + 0 representa 100.
Skins ranoa (padrão), mana e obsidian. Movimento reduzido exibe o resultado
sem rotação animada. O overlay ignora ponteiro e libera recursos no fim.

## Exploração por perspectiva e recorte

O servidor resolve os controladores autorizados. Para visão individual use
um ID JSON. Para visão combinada use uma lista dos IDs autorizados ou componha
as máscaras individuais no backend. Nunca inclua uma fonte oculta ou de outro
jogador. A lista é uma conveniência local do motor, sem mudança de evento.

```js
// Continuação do exemplo JS. Imagem inteira 320 × 160 em pixels originais.
grid.crop_box = {left:0, top:0, right:320, bottom:160}
const first = call(engine.visibility, state, 'a')
const saved = JSON.stringify(first.explored)
const restored = {...state, explored:JSON.parse(saved)}
const dark = call(engine.visibility, {...restored,map:{...state.map,ambient:0}}, 'a')
// Sem luzes: visible=[], dim=[], token_ids=['a'], explored retém first.explored.
const second = {...state.tokens[0],id:'b',center:{x:240,y:64}}
const shared = call(engine.visibility, {...state,tokens:[...state.tokens,second]}, ['a','b'])
```

Persistir a memória no servidor por campanha, encontro, jogador/perspectiva,
mapa e recorte. Na reconexão restaurar somente a chave correspondente.
A projeção deve entregar a memória anterior mesmo quando a máscara atual
estiver vazia e a perspectiva continuar autorizada. Apenas visible e dim
contribuem para visão atual. Nunca calcular token_ids a partir de explored.
Um recorte diferente usa sua própria chave. Se polígonos históricos do
mesmo mapa forem fornecidos ao motor, ele os intersecta com o recorte.
A deduplicação geométrica usa chaves com precisão de 1e-8 px, preservando
as coordenadas originais. Não há união topológica de polígonos distintos.

Sem recorte solicitado, preencher crop_box com (0,0,largura,altura) antes
da chamada. Um valor null não contém as dimensões da imagem. A borda
direita/inferior é um vértice geométrico permitido, não um índice de pixel.

Verificação: python3 -B tests/bindings.py compara listas de IDs, contagens
e todos os vértices das três máscaras com tolerância absoluta de 1e-8 px.
Cobre imagem completa 320 × 160 e caixa (30,20,290,140), reabertura sem
duplicação, deslocamento, escuridão e reinterseção de memória histórica.

## Integração 04B — autoridade do servidor

- A função visibility calcula exclusivamente perspectivas de jogador, inclusive
  VIEW_AS. O servidor escolhe as fontes por propriedade ou perspectiva autorizada.
  IDs de observadores gm_only são inválidos. Luzes vinculadas a esses tokens são
  ignoradas antes de validar a posição da âncora e calcular sombras. Luzes fixas
  não têm camada no contrato v1. Nunca converter uma fonte privada em luz fixa.
- O mestre autenticado sem VIEW_AS continua recebendo o estado integral com as
  luzes originais pelo retorno antecipado de perspective (estado, None). Não
  usar um campo role recebido do cliente para selecionar esse caminho.
- Separar a memória histórica já gravada antes do reparo se houver suspeita de
  contaminação. Os polígonos não contêm proveniência para reconstrução seletiva.
- Após validar sessão, autorização, turno, revisão e dados, o adaptador Python
  chama o motor nativo no estado autoritativo sob a mesma transação. Exemplo
  para o adaptador Rust de combat.py, com s, d e t já validados:

```python
result = engine.call("movement", s, d.model_dump())
if result.get("allowed") is not True:
    raise ValueError("blocked")
cost = p.TypeAdapter(p.Distance).validate_python(result["cost_m"], strict=True)
t.spent_m += cost
t.center = d.waypoints[-1]
```

Revalidar o estado ao persistir. Não comparar spent_m + cost com o limite em
Python. EPS pertence somente ao Rust. Usar remaining_m para exibir saldo,
sem autorizar por status ou arredondar o custo. Falhas do motor impedem a
mutação. Recarregar o módulo nativo e atualizar o par JS/WASM na integração.
