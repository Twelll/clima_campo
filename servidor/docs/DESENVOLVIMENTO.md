# Desenvolvimento e manutenção

Execute os comandos na raiz de `servidor/`. Não há dependências pip ou npm.

## Aplicação local

```bash
python3 -m app --host 127.0.0.1 --port 49173
```

A entrada fica em `app/__main__.py`. `app/servidor.py` trata HTTP, validação,
autenticação e gravação; `app/painel.py` concentra as consultas. Os arquivos
públicos ficam em `app/static/` e são servidos por uma lista explícita de rotas.

O banco local usa `data/dados.sqlite3`; o banco do Docker usa
`/dados/dados.sqlite3`, no volume. Ao iniciar, o servidor cria a tabela e os
índices que faltarem, sem apagar registros.

## Testes

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

Os 17 testes usam HTTP em loopback e bancos temporários. Cobrem recebimento,
validação, autenticação, persistência, reenvio sem duplicação, consultas,
filtros, agrupamento dos gráficos, arquivos públicos e exportação CSV.

No navegador, vale conferir também os estados sem dados, erros de acesso,
filtros, CSV, avisos já visualizados e o layout em telas estreitas. Os testes
automáticos não substituem a execução no Docker nem o teste com Arduino e ESP32.

## Organização

- Código e recursos públicos: `app/`.
- Testes automatizados: `tests/`.
- Guias por assunto: `docs/`.
- Configuração do Docker: raiz de `servidor/`, permitindo `docker compose up` direto.
- Dados locais: `data/`, ignorada pelo Git e excluída da imagem.

A imagem recebe somente `app/`; testes, documentação, `.env`, bancos e caches
ficam fora dela. O Docker Compose é a forma de implantação; a execução local
com Python serve para desenvolvimento.
