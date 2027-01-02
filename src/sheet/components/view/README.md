# Integração visual v1

Importe { GuildCardSidebar, TacticalHeader, GrimoireTabs, SheetView } de ./index.js e carregue ../../theme/theme.css.
Cada função recebe um objeto de props do contrato e retorna HTMLElement. SheetView(props) monta as três zonas em .sheet-grid. Para montagem separada use o mesmo contêiner .sheet-grid.
Tema claro por padrão. Use data-theme="dark" no ancestral para Labirinto de Begaritt.
Callbacks opcionais onResourceDelta(resourceId, delta), onAction(entry), onOpenLocationInAtlas(locationId).
Forneça portraitUrl já resolvida pelo controlador, locationNames (objeto por ID) e slots opcionais.
slots.identity, portrait, resources, traits, attributes, derived, favorites e grimoire recebem (defaultNode, props) e devolvem o Node que substitui ou envolve a zona. Sem slot preservamos a apresentação.

## Verificação

Na raiz do projeto com Node, Playwright, axe-core, Chromium e Python com o core, execute
`node src/sheet/components/view/test.cjs`. CHROME pode indicar o caminho do Chromium.
O teste usa as duas sementes e os editores disponíveis no mesmo checkout. Não requer banco ou API.
Em recursos, o controlador recebe o delta solicitado e aplica os limites.
O selo recebe a patente do ruleset. Sem retrato autorizado, a moldura mostra a inicial.
Descrições, biografia e traços aceitam negrito e código inline. HTML e links ficam como texto literal. A Mesa não executa rolagens nem deduz custos.

## Identidade e entradas

O banner apresenta origin. A identidade inclui alias, race e age quando disponíveis.
As patentes vêm de ruleset.tiers[item.tier_id], independentes da maestria do personagem.
Magias usam ruleset.schools[item.category_id]. Custos usam os nomes de ruleset.resources.
A fórmula é texto descritivo separado, sem interpretação ou execução. Campos ausentes não reservam espaço.
