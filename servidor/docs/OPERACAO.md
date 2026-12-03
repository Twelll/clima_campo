# Operação do servidor

Execute os comandos deste guia dentro da pasta `servidor/`. Consulte também o
[README](../README.md).

## Pré-requisitos

Docker Engine e plugin Docker Compose v2:

```bash
docker --version
docker compose version
```

O container é Linux e usa a imagem oficial do Python para a arquitetura da
máquina. Instalação do Docker no Ubuntu: https://docs.docker.com/engine/install/ubuntu/

## Subir o serviço

Toda a implantação está na pasta `servidor/` (`docker-compose.yml`, `Dockerfile`,
`.env.example` e `app/`):

```bash
test -f .env || cp .env.example .env
docker compose config
docker compose up -d --build
docker compose ps
curl http://127.0.0.1:49173/health
```

O primeiro comando só cria o `.env` se ele ainda não existir. O teste deve
retornar `{"status":"ok"}`, e `docker compose ps` deve mostrar o serviço como
`healthy`. Se o Docker exigir privilégios, use `sudo docker ...`.

### Porta

A porta externa padrão é **49173**; a 8080 é usada apenas dentro do container.
O host publica a 49173 em suas interfaces de rede para que o ESP32 o alcance.
Para trocar, edite o `.env`:

```dotenv
PORTA_HTTP=49174
ESTACAO_API_TOKEN=
```

Depois execute `docker compose up -d` e atualize a URL no ESP32 pelo monitor
serial. Para consultar o mapeamento: `docker compose port receptor 8080`.

### Dados e token

O histórico fica em `/dados/dados.sqlite3`, em um **volume nomeado do Docker**.
Reconstruir a imagem, reiniciar o serviço ou usar `docker compose down` preserva
o volume. **`docker compose down -v` apaga o volume e o histórico.** O volume é
local a cada máquina: copiar o projeto para outro computador não copia o banco.

Opcionalmente, preencha `ESTACAO_API_TOKEN` no `.env` e configure o mesmo valor
no ESP32 com `token VALOR` e `salvar`. A API foi feita para rede local: como usa
HTTP, o token não é criptografado no caminho.

## Configurar o ESP32 sem recompilar

Carregue `esp32/esp32.ino` com seus arquivos `.h`. No monitor serial, use
**115200 baud**, final de linha **nova linha**, e envie um comando por vez:

```text
ssid NOME_DA_REDE
senha SENHA_DA_REDE
servidor http://IP_DO_SERVIDOR:49173/api/medicoes
salvar
status
```

A lista completa de comandos está em [`../../esp32/README.md`](../../esp32/README.md).
A configuração é aplicada sem reiniciar, fica salva na NVS e tem prioridade
sobre os valores iniciais de `esp32/config.h`.

Use o IP de rede do **host** que executa o Docker, e não o IP interno do
container nem `localhost`. Ao trocar de rede, o IP do host pode mudar e precisa
ser atualizado no ESP32. O comando `hostname -I` lista os endereços, mas pode
incluir interfaces virtuais (bridges do Docker e VPNs) que o ESP32 não alcança.

## Demonstração com rede móvel

Para apresentar o sistema fora de casa, o servidor pode rodar num notebook e a
rede pode ser o roteador do celular, em **2,4 GHz** (o ESP32 não usa 5 GHz):

```text
Arduino + sensores → NRF24L01 → ESP32
                                 │
                         roteador do celular
                                 │
                       notebook com Docker
```

1. Construa a imagem com antecedência (`docker compose build`), pois a primeira
   construção baixa a imagem do Python.
2. Teste antes com a mesma rede, senha e faixa de 2,4 GHz.
3. Conecte notebook e ESP32 à rede e salve no ESP32 o IP atual do notebook.
4. Suba o serviço com `docker compose up -d`, teste `/health` e acompanhe
   `docker compose logs -f receptor`.
5. Confira `[HTTP] ... HTTP 201` no monitor serial do ESP32.

Com a imagem já construída, a coleta e a API não precisam de internet. Desative
o desligamento automático do roteador do celular e a suspensão do notebook.

Alguns celulares isolam os dispositivos conectados entre si. Se `/health`
funciona no notebook, mas o ESP32 não alcança o IP dele, verifique esse
isolamento e o firewall do host.

## Testes

### 1. API e persistência

Envie uma leitura fictícia (com token habilitado, adicione
`-H 'Authorization: Bearer SEU_TOKEN'`):

```bash
curl -i http://127.0.0.1:49173/api/medicoes \
  -H 'Content-Type: application/json' \
  -d '{"dispositivo":"teste","inicializacao":"teste01","sequencia":1,"recebido_ms":2000,"temp_aht":25.12,"umidade":60.25,"pressao":1013.25,"temp_bmp":26.0}'
```

Esperado: HTTP 201 no primeiro envio e 200 ao repetir, sem duplicar a medição.
Reinicie com `docker compose restart receptor` e repita a mesma leitura: a
resposta 200 confirma que o histórico foi preservado.

Para consultar o banco dentro do container:

```bash
docker compose exec -T receptor python -c "import sqlite3; c=sqlite3.connect('/dados/dados.sqlite3'); print(*c.execute('SELECT recebido_em,temp_aht,umidade,pressao,temp_bmp FROM medicoes ORDER BY id DESC LIMIT 10'), sep='\n')"
```

### 2. Hardware e rede

- Confira o caminho completo Arduino → rádio → ESP32 → servidor e a gravação no banco.
- Desligue a rede por alguns instantes e religue: a leitura pendente deve ser
  reenviada sem duplicar registros. O ESP32 guarda somente a medição mais
  recente; não há fila de histórico.
- Acompanhe pelo menos dois ciclos de coleta.
- Troque SSID, senha e servidor pelo monitor serial, salve e confira a nova conexão.
- Reinicie o ESP32 e confirme que a configuração foi mantida. A leitura pendente
  em RAM é perdida, mas a configuração e o banco do servidor não.

### 3. Suíte automática

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

São 17 testes: nove do recebimento e oito do painel. Cobrem autenticação,
validação, persistência, reenvio sem duplicação, arquivos do painel, filtros,
ausência de dados, resumo, agrupamento, ponto de orvalho e exportação CSV.
Usam servidor HTTP em loopback e banco temporário, e não substituem os testes
com o hardware nem a execução real do container.

## Diagnóstico de tempo de resposta

O receptor envia cabeçalhos e corpo da resposta numa única escrita, usa
`TCP_NODELAY` e fecha a conexão após responder. Os logs `[TEMPO_SERVIDOR]`
identificam dispositivo, boot e sequência e mostram:

- `corpo`: leitura e validação do JSON depois dos cabeçalhos.
- `banco`: abertura do SQLite, inserção ou verificação de repetição e commit.
- `envio`: escrita da resposta no socket. Não comprova que o ESP32 a recebeu.

Compare a sequência com a linha `[HTTP]` do ESP32, que mostra o tempo total da
requisição. Se banco e envio forem rápidos e o ESP32 demorar, o atraso está na
rede; se `corpo` demorar, parte do tempo foi gasta recebendo o JSON.

## Observações do protocolo

- O pacote de rádio tem quatro `float` (16 bytes), com o mesmo tamanho
  configurado no Arduino e no ESP32.
- Se o BMP280 não inicializar, o Arduino envia NaN nos campos dele e o ESP32 os
  converte para `null`. Um BMP280 que inicializa mas mede errado não é detectado.
- `recebido_em` é o horário UTC de chegada ao servidor; `recebido_ms` é o tempo
  desde o boot do ESP32 na recepção por rádio. Um reenvio atrasado é registrado
  com o horário em que chegou ao servidor.
- Pressão em hPa; temperaturas em °C.
