# RPG Website

Tela de acesso em HTML, CSS e JavaScript com uma API em Python e um módulo de estudo em Rust. A tela preserva a animação do pergaminho. Entrar e Criar conta exibem avisos locais. Ainda não há autenticação, armazenamento de senhas ou sessão.

## Abrir o site

Para ver apenas a tela, abra [src/APP/index.html](src/APP/index.html) diretamente no navegador. A animação começa sozinha. O CSS, o JavaScript e a imagem são arquivos locais.

Para executar o site e a API juntos, use Docker com Compose na raiz do repositório.

```bash
docker compose up --build -d --wait
```

- [Tela de acesso](http://127.0.0.1:8080/app/)
- [Documentação interativa da API](http://127.0.0.1:8080/docs)
- [Exemplo de cálculo em Rust](http://127.0.0.1:8080/api/exemplo/dano?ataque=12&defesa=5)

O serviço escuta em `127.0.0.1:8080` no computador. Para escolher outra porta, use `SITE_PORT=8081 docker compose up --build -d --wait`. Para interromper o serviço, use `docker compose stop`. Rode o comando de build novamente depois de modificar os fontes.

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

O navegador é direcionado de `/` para `/app/` quando pede `text/html` como primeiro tipo, sem parâmetros. A rota raiz mantém a resposta JSON original para os demais clientes. Apenas a interface e as imagens são montadas como diretórios públicos.

## Do Python ao Rust

Abra [main.py](src/CORE/python/main.py) e procure `exemplo_dano`. O FastAPI recebe dois inteiros entre 0 e 4.294.967.295. Uma entrada fora desse intervalo produz HTTP 422 antes de chamar a biblioteca.

No [lib.rs](src/CORE/rust/src/lib.rs), `calcular_dano` recebe dois valores `u32`. A expressão `ataque.saturating_sub(defesa)` desconta a defesa e devolve zero se a defesa for maior que o ataque. Por exemplo, 12 contra 5 retorna 7 e 2 contra 10 retorna 0. A fórmula serve para estudo, sem definir as regras de combate do jogo.

O PyO3 expõe a função com `#[pyfunction]` e registra o módulo com `#[pymodule]`. O maturin compila e empacota o código em uma extensão que o Python importa diretamente. Um único processo Uvicorn atende o site e a API.

Com o serviço ativo, compare as chamadas HTTP e Python.

```bash
curl 'http://127.0.0.1:8080/api/exemplo/dano?ataque=12&defesa=5'
docker compose exec site python -c 'from rpg_core import calcular_dano; print(calcular_dano(2, 10))'
```

## Testes e desenvolvimento

O Docker executa os testes Rust durante a compilação. Para testar também a API e os arquivos estáticos, use o estágio de testes. As ferramentas de desenvolvimento ficam fora da imagem final.

```bash
docker build --target testes --progress=plain .
```

Como primeiro exercício, adicione um caso para ataque 20 e defesa 3 ao bloco `mod tests` em `lib.rs`. O resultado esperado é 17. Repita o build para verificar a mudança. O compilador está no estágio `rust` do Dockerfile.

Para repetir somente os testes Rust pelo Docker, execute o estágio de compilação.

```bash
docker build --target rust --progress=plain .
```

Para desenvolvimento sem Docker, use Python 3.13, Rust 1.90 com Cargo e um compilador C. Execute na raiz com um ambiente Python virtual ativo.

```bash
python -m pip install -r src/CORE/python/requirements-dev.txt
python -m pip install ./src/CORE/rust
cargo test --locked --manifest-path src/CORE/rust/Cargo.toml
(cd src/CORE/python && python -m unittest discover -s tests -v)
python -m uvicorn main:app --app-dir src/CORE/python --host 127.0.0.1 --port 8081
```

Reinstale o pacote local depois de editar Rust. A instalação usa o `Cargo.lock` versionado. O `.gitignore` exclui ambientes virtuais, segredos locais e artefatos de compilação. O `.dockerignore` está vazio por decisão do projeto. Mantenha os arquivos privados fora de `src/APP` e `images`.
