# Cartão da Guilda e Grimório de Ranoa · Contrato v1

## Superfície disponível

- `src.sheet.schemas` exporta `Ruleset`, `CharacterSheet`, `AttributeEntry`,
  `ResourcePool`, `MasteryTrack`, `SkillOrSpell`, `EquipmentItem`,
  `SpecialTrait`, `AtlasLocationRef` e `Portrait`. Os modelos Pydantic
  são a referência de tipos, campos obrigatórios, padrões e defaults.
  Para obter um JSON Schema, chame `CharacterSheet.model_json_schema()`
  ou `Ruleset.model_json_schema()`. Campos extras e coerções são recusados.
- `src.sheet.core.validate_ruleset(ruleset: Ruleset) -> None` confere
  limites, referências entre catálogos e ordens completas.
- `src.sheet.core.resolve_sheet(sheet: CharacterSheet, ruleset: Ruleset,
  location_ids: set[str]) -> dict[str, dict[str, int]]` valida o conjunto,
  sem mutação, e retorna exatamente `attributes`, `resource_maxima` e
  `derived`, cada um indexado pelo ID correspondente.
- Entradas JSON passam primeiro por `model_validate_json`.
  Capture `pydantic.ValidationError` para erros de estrutura e
  `ValueError` do core para regras e referências. Mostre erro recuperável
  e mantenha o rascunho anterior à tentativa de salvamento.

`data/rulesets/mushoku_default.json` é a configuração inicial.
`sword_guild.json` e `ranoa_student.json` na mesma pasta são sementes
de demonstração. Catálogos indexados por ID permitem renomear rótulos sem
alterar referências. `tier_order` e `rank_order` vão do menor ao maior.
IDs são strings ASCII minúsculas estáveis. Os IDs de habilidade,
equipamento e traço pertencem à respectiva lista. O catálogo de perícias
fornece sugestões para criar entradas. Habilidades personalizadas são
aceitas nas categorias configuradas. As maestrias referenciam escolas
ou estilos e níveis do ruleset. Uma trilha ausente significa sem maestria.

## Identidade, patentes e fórmulas descritivas

`CharacterSheet` aceita `alias`, `race` e `origin` como texto
de 1 a 120 caracteres, e `age` como inteiro não negativo. Zero é idade
informada. Campos ausentes ou nulos representam dados não informados.
`origin` é texto de apresentação. A navegação usa `locations`.

`SkillOrSpell` e `EquipmentItem` aceitam `tier_id` e `formula`
opcionais, além de `costs` (mapa recurso → quantidade, vazio por padrão).
Resolva a patente em `ruleset.tiers[tier_id]`. Para magia, resolva a
escola em `ruleset.schools[category_id]`. Perícias e equipamentos
usam seus próprios catálogos de categoria. O core rejeita IDs
desconhecidos. `formula` é texto descritivo de até 1000 caracteres,
exibido como texto puro. Somente as fórmulas numéricas do ruleset
participam dos cálculos. Custos são informativos e não consomem recursos.
JSON v1 anterior continua válido e recebe os defaults na normalização.

## Cálculo e apresentação

A ficha inclui cada atributo e recurso exatamente uma vez.
Atributo efetivo é `manual_override` se definido. Caso contrário,
aplique a soma dos `attribute_bonuses` ao `base` e limite o resultado
ao intervalo do atributo. Bônus são inteiros assinados por ID de
atributo. Traços sempre contribuem. Cada entrada de equipamento contribui
uma vez quando equipada, independentemente da quantidade. A carga bruta
é a soma de `weight × quantity` de todo o equipamento. Peso inteiro e
bônus ausentes valem zero. A unidade é a mesma em todo o ruleset.
`calculate_load(sheet)` e `calculate_bonuses(sheet, ruleset)` são puras. O máximo
do recurso segue o override ou a fórmula. Ausência e `null` são
equivalentes. Zero é um override explícito. A fórmula usa inteiros e é
`base + soma(atributo_efetivo × coeficiente) + carga_bruta × load_coefficient`, limitada ao intervalo
inclusivo configurado. O coeficiente de carga é inteiro assinado e vale zero
quando ausente. O ruleset inicial publica `derived.load` e `derived.dodge`.
Overrides e atributos fora dos limites falham.
Recurso atual precisa estar entre zero e o máximo efetivo. Se uma edição
baixar o máximo, o formulário deve ajustar o atual no mesmo rascunho
antes de salvar. O core jamais desconta custos ou muda o valor atual.
`silent_casting` pertence ao recurso e só pode ser verdadeiro quando
`allows_silent_casting` estiver habilitado. Na configuração inicial é Mana.

Exiba itens por `order` crescente, com desempate pelo ID ASCII crescente.
O filtro de favoritos usa `favorite` e mantém essa ordem. Tags são
identificadores para filtragem. Custos são quantidades por ID de recurso.
Markdown é texto do usuário. Renderize com HTML bruto desabilitado
e com links limitados a HTTP(S), ou mostre como texto. O retrato é
opcional. Resolva `asset_id` por catálogo de mídia local autorizado.
`x` e `y` são pontos focais de 0 a 1 a partir do topo esquerdo.
`zoom` é o fator de escala sobre o preenchimento inicial do quadro.

## Estado e componentes para a próxima etapa

O estado pertence ao controlador. Os componentes recebem
`{ mode, sheet, ruleset, resolved, error }`, com `mode` igual a
`"view"` ou `"edit"`. `sheet` é o snapshot salvo em visualização
e o rascunho em edição. `resolved` é a projeção do snapshot exibido
ou `null` enquanto o rascunho estiver inválido. `error` é uma
mensagem ou `null`. Os componentes tratam os dados como somente leitura
e notificam por callbacks síncronos, com retorno ignorado.

| Callback | Efeito no controlador |
| --- | --- |
| `onEdit()` | Copia o snapshot salvo e abre edição. |
| `onChange(nextSheet)` | Entrega o rascunho completo com o mesmo ID e versões. Revalida e atualiza a projeção. |
| `onSave()` | Valida e grava. Publica o snapshot e volta ao modo visual só após sucesso. Em erro mantém a edição. |
| `onCancel()` | Descarta o rascunho e volta à última ficha salva. |
| `onOpenLocationInAtlas(locationId)` | Solicita navegação usando o ID de `locations[].location_id`, como `sharia`. Sem adaptador Atlas, desabilite a ação. |

O controlador bloqueia salvamentos simultâneos. Abrir Atlas não
altera a ficha. Em integração, as localidades precisam pertencer ao
catálogo visível ao usuário. A validação da demonstração usa
`storage/atlas/catalog/records.json`, lista `places`.

## Demonstração e persistência

O adaptador está em `src.sheet.core.persistence.SheetStore`. O arquivo
`<demo_dir>/<sheet_id>.json` é a fonte de verdade. O operador configura
`demo_dir` explicitamente dentro da área autorizada do módulo, em um
diretório privado existente e fora da raiz HTTP. Use uma instância
do store e um worker por diretório de demonstração. As sementes e o ruleset são somente
leitura. O processo Python serve a interface e a API na mesma origem,
vinculada a `127.0.0.1`, com porta exclusiva, validação de Host e Origin
nas escritas e sem CORS. A demo dispensa sessão e bancos do site.

### Assinaturas do adaptador Python

| Assinatura | Comportamento |
| --- | --- |
| `load_sheet(sheet_id: str) -> Snapshot` | Lê o arquivo local ou, apenas se ausente, a semente com o mesmo ID. Lança `SheetError("not_found", ...)` se ambos faltarem. |
| `save_sheet(sheet: CharacterSheet, expected_revision: str \| None) -> Snapshot` | Valida e grava o documento, comparando a revisão esperada com a do arquivo atual. `None` exige arquivo ausente, inclusive ao salvar uma semente pela primeira vez. |
| `import_sheet(content: bytes) -> Snapshot` | Valida JSON UTF-8 e devolve uma prévia com revisão nula, sem gravar. O usuário confirma e usa o fluxo regular de salvamento. |
| `export_sheet(sheet_id: str) -> bytes` | Serializa a ficha carregada em JSON UTF-8. Exporta a versão salva ou a semente quando ainda não houver arquivo. |

`Snapshot` tem `{sheet, resolved, revision}`. `resolved` tem o formato
de `resolve_sheet`. `revision` é uma string opaca que identifica o
conteúdo salvo ou `null` para semente e prévia. A revisão pertence ao
snapshot, fora do documento `CharacterSheet`. O servidor valida tanto a
estrutura quanto as referências e os limites antes de projetar ou gravar.
A ficha persistida ou exportada inclui apenas os campos do schema,
normalizados com `model_dump(mode="json")`.

### Transporte entre JavaScript e Python

Monte `src.sheet.core.http.create_router(store, origin)` na aplicação
FastAPI isolada. Passe a origem HTTP exata da prévia, incluindo a porta.
Mantenha a política de loopback e de ativos no servidor hospedeiro.
As rotas POST e PUT exigem Origin e Host correspondentes e tipo
`application/json`. Origem inválida recebe 403 `invalid_origin`.
O documento de ficha pode ter até 1 MiB em UTF-8.

| HTTP | Função JavaScript | Entrada e resposta |
| --- | --- | --- |
| `GET /demo/api/sheets/{id}` | `loadSheet(id): Promise<Snapshot>` | Retorna o snapshot. |
| `PUT /demo/api/sheets/{id}` | `saveSheet(sheet, expectedRevision): Promise<Snapshot>` | JSON `{sheet, expected_revision}`. O ID da URL deve coincidir com o da ficha. Retorna o snapshot salvo. |
| `POST /demo/api/import` | `importSheet(file): Promise<Snapshot>` | Envia os bytes do `File` selecionado com `Content-Type: application/json`. Retorna a prévia. |
| `GET /demo/api/sheets/{id}/export` | `exportSheet(id): Promise<Blob>` | Retorna `application/json` como anexo `<id>.json`. |
| `POST /demo/api/resolve` | `resolveDraft(sheet): Promise<Snapshot>` | Recebe o JSON da ficha e devolve a projeção com revisão nula, sem gravar. |

O JavaScript nativo usa `fetch` da mesma origem. O controlador mantém a
revisão carregada para salvar e ignora projeções de rascunhos anteriores
quando as respostas chegam fora de ordem. O ruleset usado pelo Python é
servido como ativo somente leitura para os rótulos da interface. Para
importar sobre ficha existente, carregue o destino e peça confirmação
explícita antes de enviar a revisão desse destino. Para arquivo novo,
use revisão nula. O fluxo funciona com o armazenamento do navegador
desativado. `localStorage` pode guardar preferências visuais.

### Integridade e falhas

Valide o ID com o tipo `Id` antes de formar qualquer caminho. Use somente
o diretório configurado e recuse links simbólicos e arquivos não regulares.
No processo único da demo, serialize por ficha a conferência da revisão e
a escrita. Grave em temporário exclusivo no mesmo diretório, sincronize
o conteúdo e publique por substituição atômica. Falhas antes da troca
preservam o arquivo anterior. Após falha com resultado incerto, recarregue
a revisão antes de reenviar. Uma leitura de arquivo inválido deve falhar,
preservar seus bytes e impedir sobrescrita pelo fluxo comum.

Responda erros como `{error: {code, message}}`, sem expor caminhos do host.
Use 404 `not_found` para ficha inexistente, 409 `revision_conflict` para
revisão divergente, 422 `invalid_sheet` para entrada inválida (incluindo
JSON ilegível ou versão incompatível), 500 `corrupt_file` para arquivo
persistido inválido e 500 `io_error` para falha de disco. O controlador
mantém o rascunho após falha e oferece recarga em conflito. Mudanças nas
regras publicadas exigem nova versão e migração explícita.

## Consumo local e evidências

A partir da raiz, execute `.venv/bin/python -B -m unittest
src.sheet.core.test_contract -v`. Exemplo de consumo Python:

```python
import json
from pathlib import Path
from src.sheet.schemas import CharacterSheet, Ruleset
from src.sheet.core import resolve_sheet

data = Path("data/rulesets")
rules = Ruleset.model_validate_json((data / "mushoku_default.json").read_text())
sheet = CharacterSheet.model_validate_json((data / "ranoa_student.json").read_text())
atlas = json.loads(Path("storage/atlas/catalog/records.json").read_text())
result = resolve_sheet(sheet, rules, {place["id"] for place in atlas["places"]})
assert result["resource_maxima"]["mana"] == 43
```

Em 01/01/2027 foram entregues regras provisórias, contratos e sementes
para consumo paralelo. O core inclui o adaptador de persistência e as rotas. A montagem da
prévia, a interface e a navegação Atlas pertencem à integração.
