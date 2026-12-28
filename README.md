# SITE_MUSHOKO

Site local de RPG com cadastro, recuperação de senha, transição de entrada,
mesa e ficha de personagem. O FastAPI serve o frontend e usa MySQL para dados
de conta e do jogador. O MongoDB guarda o catálogo inicial em português,
editável com o site em execução.

## Executar localmente

1. Copie `.env.example` para `.env` se ainda não existir. Preencha
   `DB_PASSWORD` e `MYSQL_ROOT_PASSWORD` com senhas diferentes.
2. Execute `docker compose up --build -d`.
3. Abra [o site](http://localhost:8080/). Crie uma conta com um e-mail
   fictício e o nome do personagem. Para recuperar a senha, consulte
   [a caixa Mailpit](http://localhost:8025/).

As portas do site e da caixa ficam restritas ao localhost. Em um volume
MySQL já inicializado, o usuário de aplicação e sua senha precisam
corresponder ao banco existente. O entrypoint só cria usuários em novos
volumes. Consulte o guia antes de atualizar uma instalação existente.

- [Arquitetura, migrações e operação](docs/mvp.md)
- [Animação do pergaminho](docs/animacao.md)
- [Frontend](src/APP/)
- [API e persistência](src/CORE/python/)
- [Módulo de estudo em Rust](src/CORE/rust/)
