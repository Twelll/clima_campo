# Caixas 3D do AgroWeatherIoT

Gabinetes para impressão 3D dos dois nós do sistema. Todos os STL estão em `stl/`,
já virados na posição de impressão e **sem necessidade de suporte**.
Prévias da montagem em `previas/`.

| Nó | Conteúdo previsto | Peças |
|---|---|---|
| **Campo** (Arduino) | Arduino Uno R3, protoboard de 400 pontos, NRF24L01+PA+LNA com antena SMA; AHT20/BMP280 num abrigo separado | caixa vedada + tampa + gaxeta + passa-cabos + abrigo de radiação |
| **Casa** (gateway) | ESP32 DevKit (30 ou 38 pinos), NRF24L01+PA+LNA, espaço para adaptador 3,3 V / capacitor / mini protoboard | caixa ventilada + tampa |

## Por que o sensor fica fora da caixa

Se o AHT20/BMP280 ficar dentro de uma caixa fechada, ele mede o calor do sol na caixa
e do próprio Arduino, e a umidade fica presa lá dentro. Por isso o nó de campo tem
duas partes:

1. **Caixa vedada** (Uno, protoboard e rádio), com gaxeta e tampa com aba contra a chuva.
2. **Abrigo de radiação** (pratos empilhados, tipo Stevenson) para o sensor. Ele deixa
   o ar passar e protege a placa do sol e da chuva. O cabo I²C de 4 fios (VCC, GND, SDA,
   SCL) vai da caixa até o abrigo. Até ~1 m costuma funcionar bem em 100 kHz.

## Lista de peças para imprimir

| Arquivo | Qtd | Material | Observação |
|---|---|---|---|
| `campo_1_caixa_base` | 1 | PETG ou ASA | 155 × 156 × 53 mm |
| `campo_2_tampa` | 1 | PETG ou ASA | já virada para imprimir |
| `campo_3_gaxeta_TPU` | 1 | TPU 95A | vai no canal da borda. Alternativa: cordão de silicone de 2 mm |
| `campo_4_passa_cabo_USB_metade_x2` | **2** | PETG | furo de 20 mm na lateral, para cabo de 4,6 mm |
| `campo_5_passa_cabo_sensor_metade_x2` | **2** | PETG | furo de 12,5 mm no fundo. Também serve um prensa-cabo PG7/M12 |
| `campo_6_abrigo_prato_x5` | **5** | PETG/ASA **branco** | Ø 90 mm |
| `campo_7_abrigo_topo` | 1 | PETG/ASA **branco** | chapéu, braço para o poste e plaqueta do sensor |
| `casa_1_caixa_base_esp32_30pinos` *ou* `_38pinos` | 1 | PLA | escolha pelo tamanho do seu ESP32 (51,5 ou 55 mm) |
| `casa_2_tampa` | 1 | PLA claro | tem uma janela de 0,6 mm sobre os LEDs |

**Não use PLA no campo:** ao sol ele amolece por volta de 55–60 °C e deforma.

### Configuração do fatiador

- Camada de 0,2 mm, bico de 0,4 mm.
- Campo: 4 perímetros, 4 camadas de topo e fundo, 25 % de preenchimento gyroid.
- Casa: 3 perímetros, 15 % de preenchimento.
- Gaxeta TPU: 100 % de preenchimento, velocidade baixa.
- Os pratos e o chapéu têm paredes a 45°, que imprimem sem suporte.

## Ferragens

**Campo:** 4 parafusos M3 × 12 de cabeça panela com arruela de borracha (tampa); 4 parafusos
M3 × 8 (fixam o Uno nos espaçadores, furo-piloto de 2,7 mm); 3 barras roscadas M3 × 100 mm e
6 porcas (abrigo); 4 abraçadeiras rosca sem fim de até 12 mm de largura, duas para a caixa
e duas para o abrigo (postes de 20 a 50 mm); abraçadeiras de nylon pequenas; silicone neutro.

**Casa:** 4 parafusos M3 × 10 (tampa); 1 abraçadeira de nylon (NRF24); opcionalmente
2 parafusos de parede com cabeça de até 7,5 mm (furos tipo fechadura no fundo).

Se quiser usar insertos M3 de latão, mude `PILOTO_M3 = 4.0` no script e gere de novo.

## Montagem: nó de campo

1. Coloque a gaxeta TPU (ou o cordão de silicone) no canal da borda da caixa.
2. Parafuse o Uno nos 4 espaçadores de 6 mm, com o USB-B voltado para a parede esquerda. Ficam
   40 mm livres para o plugue.
3. Cole a protoboard (adesivo do fundo) dentro da moldura na frente à esquerda.
4. **NRF24:** passe a rosca SMA pelo furo da parede direita. A parede ali tem só 1,6 mm,
   para sobrar rosca. Apoie a placa no bloco e prenda com abraçadeira pela fenda.
   Rosqueie a antena por fora e, se ela for articulada, dobre para cima.
5. **Cabo USB:** passe o cabo pelo furo lateral. Encaixe as duas metades do passa-cabo
   ao redor dele, por fora, e vede com silicone. Deixe uma **alça de gotejamento** (cabo
   descendo antes de subir até a caixa).
6. **Cabo do sensor:** entra pelo furo do fundo (prensa-cabo PG7/M12 ou passa-cabo).
   Passe os fios antes de crimpar os terminais dupont.
7. Respiro de 2,5 mm no fundo (canto frontal direito): cole um pedaço de tecido ou tela
   por dentro. Ele evita a condensação sem deixar entrar inseto.
8. Feche a tampa com os 4 parafusos (as orelhas ficam fora da vedação). Prenda no poste
   com duas abraçadeiras rosca sem fim pelas fendas do bloco traseiro (canal em V).

### Abrigo de radiação

1. Prenda a placa AHT20/BMP280 na plaqueta pendurada no chapéu, com abraçadeiras finas
   pelas 4 fendas.
2. Empilhe os 5 pratos sob o chapéu. As colunas encostam umas nas outras pelas faces
   planas. Passe as 3 barras M3 e aperte as porcas em cima e embaixo.
3. O cabo do sensor entra pelo vão entre dois pratos. Fixe o abrigo no poste com o braço,
   de preferência a 1,5–2 m do chão e longe de paredes ou telhados que aqueçam.

## Montagem: gateway de casa

1. Apoie o ESP32 no trilho central entre os 4 pinos-guia, com o USB voltado para o
   recorte da parede esquerda e a ponta da antena PCB encostada no batente. O trilho
   não encosta nos pinos laterais. Se quiser, prenda com fita dupla face.
2. Monte o NRF24 como no nó de campo: SMA pela parede direita e abraçadeira no bloco.
3. Os espaços livres (atrás à esquerda e na frente à direita) cabem um adaptador NRF24
   com AMS1117, o capacitor de 10–47 µF ou uma mini protoboard de 47 × 35 mm.
4. As fendas nas paredes frontal e traseira fazem a ventilação. A tampa encaixa pela aba
   interna e leva 4 parafusos.

## Medidas que valem conferir antes de imprimir

O modelo não foi impresso nem testado com as peças. Estas medidas são dados de referência
e podem variar entre fabricantes:

- **Uno R3:** furos de fixação e centro do USB-B (`UNO_USB_Y = 38.1`). O furo lateral tem
  Ø 20 mm, o que dá folga de ±3 mm.
- **NRF24L01+PA+LNA:** a altura do eixo SMA depende do bloco (25 mm no campo, 20 mm em casa).
  Se não alinhar, ajuste `nrf_h`/`nh` ou use um calço.
- **ESP32:** comprimento, largura e altura do conector USB variam bastante entre placas.
  Ajuste `ESP32_VARIANTES` se a sua for diferente.
- **Protoboard:** 82,5 × 54,5 mm (400 pontos).

## Gerar de novo / alterar

```powershell
pip install manifold3d numpy matplotlib
python gerar_caixas.py      # gera os STL em stl/
python renderizar.py        # gera as prévias em previas/
```

Todos os parâmetros (folgas, furos, dimensões das placas, número de pratos, passo do
abrigo) ficam no início de `gerar_caixas.py`.
