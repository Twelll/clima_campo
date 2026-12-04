# AgroWeatherIoT

Estação meteorológica de baixo custo para o produtor rural, desenvolvida por
engenharia reversa funcional na disciplina **Oficinas de Integração 1**
(UTFPR, Campus Apucarana, 2026).

Um nó de campo mede temperatura do ar, umidade relativa e pressão atmosférica e
envia as leituras por rádio a um gateway. O gateway as encaminha por Wi-Fi a um
servidor local, que guarda o histórico e oferece um painel web com gráficos,
alertas visuais e exportação CSV.

![Componentes do protótipo: à esquerda, o gateway (ESP32 e NRF24L01 com antena); à direita, o nó de campo (Arduino Uno, módulo AHT20/BMP280 e NRF24L01 com antena)](docs/img/componentes_prototipo.jpg)

*Componentes do protótipo. À esquerda, o gateway: ESP32 e NRF24L01 com antena.
À direita, o nó de campo: Arduino Uno, módulo AHT20/BMP280 e NRF24L01 com antena.*

## Funcionamento

![Monitores seriais do ESP32 (esquerda) e do Arduino Uno (direita) durante a operação](docs/img/serial_arduino_esp32.jpg)

*Monitores seriais em operação. O Arduino (direita) lê os sensores e recebe a
confirmação do rádio; o ESP32 (esquerda) recebe cada leitura e a envia ao
servidor, que responde HTTP 201 em cerca de 30 a 40 ms.*

![Painel web com as leituras reais da estação de campo](docs/img/painel_estacao.png)

*Painel com leituras reais da estação. A pressão registrada (~1460 hPa) está fora
da faixa física por um defeito conhecido no módulo BMP280; o painel identifica a
leitura anômala e exibe o aviso "Verificar sensor". Os valores extremos no início
dos gráficos também são leituras registradas e foram mantidos no histórico.*

## Arquitetura

```mermaid
flowchart LR
    subgraph Campo["Nó de campo"]
        S["AHT20 + BMP280"] -- I²C --> U["Arduino Uno"]
        U -- SPI --> T["NRF24L01 TX"]
    end
    subgraph Base["Gateway"]
        R["NRF24L01 RX"] -- SPI --> E["ESP32"]
    end
    subgraph Servidor["Servidor local (Docker)"]
        A["API HTTP (Python)"] --> D[("SQLite")]
        D --> P["Painel web + CSV"]
    end
    T -. "2,4 GHz" .-> R
    E -- "Wi-Fi · HTTP POST JSON" --> A
```

| Camada | Componentes | Função |
|---|---|---|
| Sensores | AHT20 (temperatura e umidade), BMP280 (pressão) | Medir o ambiente |
| Comunicação | Par NRF24L01 a 2,4 GHz, 250 kbit/s, com confirmação (ACK) | Levar as leituras do campo à base sem cabo |
| Firmware | Arduino Uno (coleta a cada 60 s), ESP32 (validação, JSON, reenvio) | Coletar, empacotar e encaminhar |
| Aplicação | Servidor Python + SQLite em Docker; painel HTML/JS | Guardar, consultar, alertar e exportar |

## Referência da engenharia reversa

A solução comercial estudada foi a **Ecowitt Wittboy GW2001** (conjunto externo
WS90 + gateway GW2000). A análise foi de caixa-preta, a partir do manual, da
ficha do fabricante e do painel web, sem desmontagem. As funções identificadas
(adquirir, transmitir, receber, disponibilizar e consultar) foram reimplementadas
com componentes próprios:

| Função | Referência comercial | AgroWeatherIoT |
|---|---|---|
| Sensores | WS90 externo; barômetro no gateway | AHT20 e BMP280 juntos no nó de campo |
| Enlace | RF abaixo de 1 GHz | Par NRF24L01 a 2,4 GHz, pacote de 16 bytes |
| Gateway | GW2000 envia a serviços na nuvem | ESP32 envia a um servidor local |
| Histórico | Plataforma ecowitt.net | SQLite próprio, sem duplicação no reenvio |
| Painel | Leituras, gráficos, exportação | Cartões, gráficos, filtros por período e turno, CSV, ponto de orvalho e alertas |

## Estrutura do repositório

| Pasta | Conteúdo |
|---|---|
| [`arduino/`](arduino/) | Firmware do nó de campo (Arduino Uno) |
| [`esp32/`](esp32/) | Firmware do gateway, configuração de Wi-Fi pelo monitor serial |
| [`servidor/`](servidor/) | API, banco, painel web, testes e Docker Compose |
| [`caixas_3d/`](caixas_3d/) | Gabinetes para impressão 3D (STL, prévias e gerador em Python) |
| [`esquema_ligacao_componentes.md`](esquema_ligacao_componentes.md) | Ligações dos sensores e dos rádios |

## Como executar

1. **Servidor:** dentro de `servidor/`, rode `cp .env.example .env` e
   `docker compose up -d --build`. O painel abre em `http://IP_DO_SERVIDOR:49173/`.
   Detalhes em [`servidor/README.md`](servidor/README.md).
2. **ESP32:** carregue `esp32/esp32.ino` pela Arduino IDE e configure Wi-Fi e
   servidor pelo monitor serial (115200 baud). Veja [`esp32/README.md`](esp32/README.md).
3. **Arduino Uno:** carregue `arduino/arduino.ino` (bibliotecas Adafruit AHTX0,
   Adafruit BMP280 e RF24). Ligue o ESP32 antes do Uno.

Testes automatizados do servidor (17 casos, somente biblioteca padrão do Python):

```bash
cd servidor
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

## Limitações conhecidas

- O módulo BMP280 do protótipo apresenta defeito e registra pressão fora da faixa
  física (~1460 hPa). Temperatura e umidade (AHT20) não são afetadas.
- Os alertas são visuais no painel, também acessível pelo celular na rede local.
  Ainda não há notificação push.
- O ESP32 guarda uma única leitura pendente em caso de falha de rede; quedas longas
  deixam lacunas no histórico.
- O alcance do enlace e o funcionamento em campo ainda precisam ser caracterizados.

## Equipe

- Thiago Wesley Pasquim de Melo
- Vinicius Gabriel Giordani Barbosa
