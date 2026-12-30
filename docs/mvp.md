# MVP local do SITE_MUSHOKO

## Persistência e migrações

No MySQL, `users` guarda e-mail, hash Argon2id e nome do personagem.
Na inicialização, a API adiciona `users.nome_personagem` como uma coluna
anulável e cria as tabelas abaixo caso estejam ausentes.

| Tabela | Dados |
| --- | --- |
| `password_resets` | Resumo do código ou token, expiração e tentativas |
| `sessoes_jogador` | Resumo da sessão, conta e expiração |
| `fichas_personagem` | Dados da ficha em JSON por conta |
| `fotos_personagem` | Foto JPEG recodificada, separada da ficha |

As contas anteriores continuam válidas. O nome antigo pode ficar vazio até
o jogador editar a ficha. O upload aceita JPEG, PNG e WebP estáticos até
2 MB. A imagem persistida tem no máximo 512 pixels de cada lado.

Para um volume já inicializado, confira a senha do usuário de aplicação e
as permissões `SELECT`, `INSERT`, `UPDATE`, `DELETE`, `CREATE`, `ALTER` e
`REFERENCES` no banco configurado. O usuário root é usado pela inicialização
do MySQL, e sua senha fica no serviço MySQL. Execute uma atualização com
o volume existente e suas credenciais atuais. [Imagem oficial do MySQL](https://hub.docker.com/_/mysql/)

## Catálogo

A carga inicial vem de [src/APP/pt-BR.json](../src/APP/pt-BR.json). O FastAPI
entrega `GET /app/textos` e incorpora novas chaves ao MongoDB preservando
os valores já editados. O navegador usa o último catálogo recebido ou o
JSON inicial quando o serviço está indisponível.

```bash
docker compose exec mongo mongosh mushoko --quiet --eval 'printjson(db.catalogos.findOne({_id:"pt-BR"}))'
docker compose exec mongo mongosh mushoko --quiet --eval 'printjson(db.catalogos.updateOne({_id:"pt-BR"},[{$set:{textos:{$setField:{field:"login.entrar",input:"$textos",value:{$literal:"Entrar no mundo"}}}}}]))'
```

Recarregue a página para ver o texto atualizado. A chave contém um ponto
literal, por isso a atualização usa `$setField`.
[Documentação do MongoDB](https://www.mongodb.com/docs/manual/core/dot-dollar-considerations/periods/)

## Interface e mídia local

A entrada reproduz o trecho fornecido da Eris, com a mini Sylphie e três
pontos sobre o vídeo. Em movimento reduzido, o indicador fica estático e
a animação é omitida. A mesa mostra nome, nível zero e miniatura quando há
foto. **Ficha do jogador** abre a página editável. Os outros cards exibem
a descrição do módulo.

Os quatro recursos de execução estão em `src/APP/midia/`: clipe curto,
trilha fornecida, efeito de lâmina e panorama. O Compose foi preparado para
teste local. O padrão da aplicação exige cookie seguro fora da configuração
HTTP de demonstração. [Guia de sessões OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)

## Regressão HTTP

Em `src/CORE/python`, com as dependências de desenvolvimento, execute
`python -B -m unittest discover -s tests -v`. Sem banco, dois casos rodam
e o caso de integração aparece como ignorado.

Para executar os três, use exclusivamente um MySQL 8.4 descartável em rede
isolada, com `DB_HOST=127.0.0.1`, `DB_PORT=3306`, `DB_NAME=mushoko_test`,
`MUSHOKO_TEST_MYSQL=1` e credenciais temporárias em `DB_USER` e `DB_PASSWORD`.
Deixe `MONGO_URI` ausente. A inicialização aplica migrações e o teste grava
duas contas e uma foto. Verifique que a suíte termina sem casos ignorados.
A prova de logout reapresenta o cookie anterior e exige 401 para ficha e foto.
