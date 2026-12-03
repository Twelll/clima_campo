# Gateway (ESP32)

Recebe as leituras do nó de campo pelo NRF24L01, valida temperatura e umidade,
monta um JSON e envia por Wi-Fi (HTTP POST) ao servidor.

## Carregar

Abra `esp32.ino` na Arduino IDE com estes arquivos na mesma pasta:

```text
esp32.ino
config.h
configuracao_rede.h
envio_rede.h
```

Instale a biblioteca **RF24** e o suporte a placas ESP32. As ligações estão em
[`../esquema_ligacao_componentes.md`](../esquema_ligacao_componentes.md).
O formato do pacote de rádio (quatro `float`, 16 bytes), o endereço, o canal e a
taxa precisam ser iguais aos do firmware do Arduino.

## Configurar a rede pelo monitor serial

Use **115200 baud**, com final de linha **nova linha**, e envie um comando por vez:

```text
ssid NOME_DA_REDE
senha SENHA_DA_REDE
servidor http://IP_DO_SERVIDOR:49173/api/medicoes
salvar
status
```

| Comando | Efeito |
|---|---|
| `ssid NOME` | Define a rede Wi-Fi (espaços são aceitos, sem aspas) |
| `senha VALOR` | Define a senha; `senha` sem argumento configura rede aberta |
| `servidor URL` | Endereço da API, no formato `http://IP:PORTA/api/medicoes` |
| `token VALOR` | Token de autenticação; `token` sem argumento remove |
| `salvar` | Grava na memória NVS e aplica sem reiniciar |
| `status` | Mostra a configuração ativa, sem exibir senha e token |
| `ajuda` | Lista os comandos |

A configuração salva na NVS permanece após desligar e tem prioridade sobre os
valores iniciais de `config.h`. Durante um envio HTTP, os comandos podem aguardar
até o fim do tempo limite da requisição.

## Funcionamento

- O ESP32 fica sempre ativo, com Wi-Fi e rádio disponíveis. A frequência das
  leituras é definida pelo Arduino.
- Cada leitura válida gera um POST com `dispositivo` (derivado do MAC),
  `inicializacao` (aleatório a cada boot), `sequencia` e os quatro valores medidos.
  Campos NaN são enviados como `null`.
- O envio usa `WiFiClient` e `HTTPClient`, de forma síncrona e com tempo limite.
- Os logs do monitor serial usam os prefixos `[RF]`, `[WiFi]` e `[HTTP]`.

## Falhas de rede

O gateway guarda **uma medição pendente**. Se o envio falhar, ela é reenviada
após 30 s. Se uma nova leitura chegar antes da confirmação, ela substitui a
pendente, com aviso no serial. Essa política prioriza o valor mais recente e
pode deixar lacunas no histórico durante quedas longas. Reiniciar o ESP32
descarta a medição pendente.

O servidor evita duplicação pela combinação de dispositivo, inicialização e
sequência: HTTP 201 indica nova gravação e HTTP 200 indica medição já gravada.

## Teste físico

1. Inicie o servidor conforme [`../servidor/README.md`](../servidor/README.md).
2. Ligue o ESP32, configure a rede se necessário e aguarde a conexão Wi-Fi.
3. Ligue o Arduino. A primeira coleta é imediata e as próximas seguem o intervalo configurado.
4. Confira, a cada coleta, uma linha `[RF]` e uma confirmação `[HTTP]`.
5. Acompanhe pelo menos dois ciclos e teste a reconexão após desligar e religar a rede.
