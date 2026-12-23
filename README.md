# RPG Website

Tela de acesso em HTML, CSS e JavaScript com uma API em Python e um módulo de estudo em Rust. A tela preserva a animação do pergaminho. Entrar e Criar conta exibem avisos locais. Ainda não há autenticação, armazenamento de senhas ou sessão.

## Abrir o site

Para ver apenas a tela, abra [src/APP/index.html](src/APP/index.html) diretamente no navegador. A animação começa sozinha. O CSS, o JavaScript e a imagem são arquivos locais.


## Organização

| Caminho | Responsabilidade |
| --- | --- |
| [images/](images/) | Ilustração original e ícone da aba |
| [src/APP/](src/APP/) | Estrutura em `index.html`, aparência em `style.css` e comportamento em `front.js` |
| [src/CORE/python/](src/CORE/python/) | FastAPI, validação das entradas HTTP e testes de integração |
| [src/CORE/rust/](src/CORE/rust/) | Biblioteca nativa `rpg_core`, manifesto e testes Rust |
| [docs/animacao.md](docs/animacao.md) | Geometria, parâmetros e verificação visual |
| [Dockerfile](Dockerfile) | Compilação do módulo, testes e ambiente de execução |
| [docker-compose.yml](docker-compose.yml) | Porta local e verificação do serviço |

