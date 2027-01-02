# Demonstração da Forja

Na raiz do projeto, use uma pasta privada existente, fora das raízes HTTP e das sementes. Para testes descartáveis em Linux, execute

    DEMO_DIR=$(mktemp -d)
    .venv/bin/python -B -m src.sheet.pages.demo "$DEMO_DIR"

Abra http://127.0.0.1:18731/pages/ . Para continuar outra sessão, informe a mesma pasta absoluta. A demonstração dispensa contas e usa a API do core. A porta é exclusiva. O teste grava apenas em duas instâncias descartáveis, nas portas 18732 e 18733. Inicie cada comando abaixo em uma sessão própria e aguarde a inicialização antes de executar os testes. Encerre ambas com Ctrl+C ao terminar.

    .venv/bin/python -B -m src.sheet.pages.validation
    .venv/bin/python -B -m src.sheet.pages.validation --variant

Na terceira sessão, execute

    node --test src/sheet/state/controller.test.mjs
    DEMO_TEST=1 node src/sheet/pages/test.cjs

A variável CHROME opcional aponta ao executável Chromium local. Em integração, defina window.onOpenLocationInAtlas antes de montar a página. Sem adaptador externo, a demonstração abre a prévia local de Roa ou Sharia.

Forja edita o rascunho. Ctrl+Z desfaz alterações aplicadas. Dentro do painel modal o desfazer é nativo. Aplicar transfere os dados do painel ao rascunho. Salvar valida e grava JSON. Exportar baixa a versão salva. Importar abre prévia com confirmação de substituição. Em conflito, preserve os valores desejados antes de recarregar.

Retratos usam asset_id no JSON e catálogo local no navegador. Se o armazenamento estiver indisponível, a imagem dura apenas na sessão da página. URLs externas são carregadas pelo navegador. O JSON não transporta a imagem. Use Exportar com retrato para levar a ficha com PNG, JPEG ou WebP enviado ao segundo navegador. Importe o pacote .ranoa.json pelo botão Importar JSON e salve. URLs externas exigem novo envio como arquivo. Patente, fórmula e custos são campos estruturados. A fórmula é descritiva. A prévia destaca negrito e trata HTML como texto.

## Mesa e Forja integradas

Na raiz, para manter os arquivos entre execuções locais, use

    mkdir -p -m 700 src/sheet/pages/.private
    .venv/bin/python -B -m src.sheet.pages.demo "$PWD/src/sheet/pages/.private"

Somente os arquivos públicos listados em demo.py são servidos. A API local dispensa autenticação e permite ler as fichas por ID. Use dados de demonstração.

Ajustar um recurso inicia um rascunho na prévia da Mesa. Voltar à Forja mantém os ajustes. Salvar confirma o JSON. Usar ação apresenta custos e fórmula sem executar texto ou debitar recursos. A prévia usa o mapa original com marcador. O link para o Atlas completo depende do site na porta 5173.
