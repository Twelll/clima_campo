# Servidor

Recebe as leituras do ESP32, armazena em SQLite e disponibiliza o painel web
(HTML, CSS e JavaScript). Usa Python 3.8+ e somente a biblioteca padrão.

## Estrutura

```text
servidor/
├── app/
│   ├── __init__.py
│   ├── __main__.py       # Entrada: python -m app
│   ├── servidor.py       # HTTP, validação e persistência
│   ├── painel.py         # Consultas, filtros e resumos
│   └── static/           # HTML, CSS, JavaScript e ícone
├── tests/                # Testes do receptor e do painel
├── docs/
│   ├── OPERACAO.md       # Docker, rede, testes e diagnóstico
│   ├── PAINEL.md         # Uso da interface e API de consulta
│   └── DESENVOLVIMENTO.md
├── data/                 # Banco da execução local (não versionado)
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
├── .gitignore
└── .env.example
```

Os comandos abaixo devem ser executados **dentro de `servidor/`**.

## Executar com Docker

Requer Docker Engine e Docker Compose v2.

```bash
test -f .env || cp .env.example .env
docker compose up -d --build
docker compose ps
curl http://127.0.0.1:49173/health
```

O painel fica em `http://IP_DO_SERVIDOR:49173/` e a API usada pelo ESP32 em
`http://IP_DO_SERVIDOR:49173/api/medicoes`. Porta e token são definidos no `.env`,
que não deve ser versionado.

O histórico fica em `/dados/dados.sqlite3`, no volume `medicoes` do projeto
Compose `estacao-meteorologica`. **`docker compose down -v` apaga o volume e o
histórico.**

## Atualizar

Depois de alterar o código, reconstrua e reinicie o serviço:

```bash
docker compose up -d --build
```

O volume é mantido, então o histórico é preservado. Os firmwares não precisam
ser regravados quando só o servidor muda. A imagem recebe apenas `app/`; o
`.dockerignore` deixa testes, documentação, `.env` e bancos de fora.

## Desenvolvimento e testes

```bash
python3 -m app --host 127.0.0.1 --port 49173
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

Na execução local, o banco padrão é `data/dados.sqlite3`, criado
automaticamente. Use `--db /caminho/banco.sqlite3` para escolher outro arquivo.
Sem Docker, defina a variável `ESTACAO_API_TOKEN` para ativar a autenticação.

## Documentação

- [Operação, rede e testes](docs/OPERACAO.md)
- [Painel e consultas da API](docs/PAINEL.md)
- [Desenvolvimento e manutenção](docs/DESENVOLVIMENTO.md)
- [Configuração do ESP32](../esp32/README.md)
