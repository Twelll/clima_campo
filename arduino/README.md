# Nó de campo (Arduino Uno)

Lê o AHT20 (temperatura e umidade) e o BMP280 (pressão e temperatura auxiliar)
pelo barramento I²C e transmite as leituras ao gateway por um NRF24L01.

## Carregar

1. Instale na Arduino IDE as bibliotecas **Adafruit AHTX0**, **Adafruit BMP280**
   e **RF24**.
2. Abra `arduino.ino`, selecione a placa **Arduino Uno** e carregue.
3. Monitor serial: **9600 baud**.

As ligações estão em [`../esquema_ligacao_componentes.md`](../esquema_ligacao_componentes.md).

## Intervalo de coleta

```cpp
constexpr unsigned long INTERVALO_LEITURA_MS = 60000UL;
```

O padrão é 60 s. Para 30 s, use `30000UL`. A primeira coleta acontece logo após
ligar a placa. O agendamento usa `millis()` com subtração sem sinal, que continua
correta quando o contador transborda, e um ciclo atrasado não gera leituras em
sequência. Entre as transmissões, o NRF24L01 fica em power-down.

## Pacote de rádio

O pacote tem 16 bytes: quatro `float` na ordem `temp_aht`, `umidade`, `pressao`
e `temp_bmp`. O mesmo formato, o endereço `00001`, o canal 108 e a taxa de
250 kbit/s estão configurados no firmware do ESP32. Os dois firmwares precisam
usar a mesma definição de `DadosClima`.

## Tratamento de falhas

- **AHT20 indisponível ou com leitura fora de -40 a 85 °C / 0 a 100 %:** o ciclo
  é descartado e o sensor é reinicializado no próximo ciclo.
- **BMP280 ausente:** os campos de pressão e temperatura auxiliar vão como NaN e
  o gateway os representa como `null`. Temperatura e umidade continuam sendo enviadas.
- **Sem confirmação do rádio (ACK):** a leitura é descartada e o próximo ciclo
  envia uma nova.

Um BMP280 que responde, mas entrega valores incorretos, não é detectado pelo
firmware. O painel sinaliza pressões fora de 300 a 1100 hPa.

## Ordem de inicialização

Ligue primeiro o gateway ESP32 e depois o Uno, para que a primeira coleta já
seja recebida.
