"""Gerador paramétrico das caixas 3D do AgroWeatherIoT.

Gera STLs já na orientação de impressão (sem suporte) para:
  * Nó de campo (Arduino Uno + protoboard + NRF24L01 PA+LNA):
      caixa vedada com gaxeta, tampa com aba anti-chuva, suporte de poste,
      passa-cabo bipartido e abrigo de radiação (pratos) para AHT20/BMP280.
  * Gateway de casa (ESP32 DevKit + NRF24L01 PA+LNA):
      caixa ventilada com berço para o ESP32, furo SMA, furos de parede.

Uso:  python gerar_caixas.py      (requer: pip install manifold3d numpy)
Todas as medidas em milímetros. Ajuste os parâmetros na seção PARÂMETROS.
"""
from __future__ import annotations

import math
import os
import struct

import numpy as np
from manifold3d import CrossSection, JoinType, Manifold

SEG = 64  # segmentos de círculo
SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stl")

# ============================== PARÂMETROS ==============================
FOLGA = 0.4           # folga geral de encaixe
PILOTO_M3 = 2.7       # furo para parafuso M3 autoatarraxante (4.0 p/ inserto)
PASSANTE_M3 = 3.4     # furo passante M3

# --- Arduino Uno R3 ---
UNO_L, UNO_W = 68.6, 53.3
UNO_FUROS = [(13.97, 2.54), (15.24, 50.8), (66.04, 7.62), (66.04, 35.56)]
UNO_USB_Y = 38.1      # centro do conector USB-B em relação à borda inferior
UNO_STANDOFF = 6.0

# --- Protoboard 400 pontos ---
PROTO_L, PROTO_W = 82.5, 54.5

# --- NRF24L01 + PA + LNA (antena SMA) ---
NRF_W = 16.0          # largura da placa
NRF_SMA_FURO = 6.8    # rosca SMA 1/4"

# --- ESP32 DevKit (duas variantes) ---
ESP32_VARIANTES = {"30pinos": (51.5, 28.5), "38pinos": (55.0, 28.5)}
ESP32_TRILHO = 6.0    # altura da placa acima do fundo


# ============================== PRIMITIVAS ==============================
def caixa(x0, x1, y0, y1, z0, z1) -> Manifold:
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cil(x, y, z0, h, r, r2=None, seg=SEG) -> Manifold:
    return Manifold.cylinder(h, r, r if r2 is None else r2, seg).translate([x, y, z0])


def cil_x(y, z, x0, x1, r) -> Manifold:
    """Cilindro ao longo do eixo X."""
    return Manifold.cylinder(x1 - x0, r, r, SEG).rotate([0, 90, 0]).translate([x0, y, z])


def ret_arred(w, h, r) -> CrossSection:
    return CrossSection.square([w - 2 * r, h - 2 * r], center=True).offset(
        r, JoinType.Round, circular_segments=SEG)


def circulo(x, y, r) -> CrossSection:
    return CrossSection.circle(r, SEG).translate([x, y])


def faixa(contorno: CrossSection, largura) -> CrossSection:
    return contorno.offset(largura / 2, JoinType.Round, circular_segments=SEG) - \
        contorno.offset(-largura / 2, JoinType.Round, circular_segments=SEG)


def poligono(pontos) -> CrossSection:
    """Polígono simples; corrige a orientação para anti-horário."""
    p = list(pontos)
    area = sum(p[i][0] * p[i - 1][1] - p[i - 1][0] * p[i][1] for i in range(len(p)))
    return CrossSection([p[::-1] if area > 0 else p])


def prisma(pontos_xy, z0, z1) -> Manifold:
    return poligono(pontos_xy).extrude(z1 - z0).translate([0, 0, z0])


def uniao(*ms) -> Manifold:
    return Manifold.batch_boolean(list(ms), __import__("manifold3d").OpType.Add)


def para_mesa(m: Manifold, virar=False) -> Manifold:
    """Coloca a peça apoiada em z=0 (virada de cabeça para baixo se pedido)."""
    if virar:
        m = m.rotate([180, 0, 0])
    (x0, y0, z0, x1, y1, z1) = m.bounding_box()
    return m.translate([-(x0 + x1) / 2, -(y0 + y1) / 2, -z0])


def salvar_stl(m: Manifold, nome: str):
    os.makedirs(SAIDA, exist_ok=True)
    if m.is_empty() or m.status().name != "NoError":
        raise RuntimeError(f"{nome}: geometria inválida ({m.status()})")
    malha = m.to_mesh()
    v = np.asarray(malha.vert_properties)[:, :3].astype(np.float32)
    t = np.asarray(malha.tri_verts).astype(np.int64)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    n = np.cross(b - a, c - a)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    dados = np.zeros(len(t), dtype=[("n", "<f4", 3), ("a", "<f4", 3), ("b", "<f4", 3),
                                     ("c", "<f4", 3), ("attr", "<u2")])
    dados["n"], dados["a"], dados["b"], dados["c"] = n, a, b, c
    caminho = os.path.join(SAIDA, nome + ".stl")
    with open(caminho, "wb") as f:
        f.write(b"AgroWeatherIoT - " + nome.encode()[:62].ljust(63))
        f.write(struct.pack("<I", len(t)))
        f.write(dados.tobytes())
    x0, y0, z0, x1, y1, z1 = m.bounding_box()
    print(f"{nome:34s} {x1-x0:6.1f} x {y1-y0:6.1f} x {z1-z0:5.1f} mm  "
          f"vol {m.volume()/1000:6.1f} cm3  genus {m.genus():3d}  {m.status()}")
    return caminho


# ======================= CAIXA GENÉRICA COM ORELHAS =====================
class Caixa:
    """Caixa retangular com orelhas de parafuso externas nos 4 cantos."""

    def __init__(self, ix, iy, iz, parede, fundo, raio, r_orelha, gaxeta):
        self.ix, self.iy, self.iz = ix, iy, iz
        self.parede, self.fundo, self.raio = parede, fundo, raio
        self.ox, self.oy = ix / 2 + parede, iy / 2 + parede
        self.H = fundo + iz
        self.r_orelha = r_orelha
        self.gaxeta = gaxeta
        self.orelhas = [(sx * self.ox, sy * self.oy) for sx in (-1, 1) for sy in (-1, 1)]
        self.contorno = ret_arred(2 * self.ox, 2 * self.oy, raio)
        for (x, y) in self.orelhas:
            self.contorno = self.contorno + circulo(x, y, r_orelha)
        self.cavidade = ret_arred(ix, iy, max(raio - parede, 1.0))
        # linha central da gaxeta = meio da parede
        self.linha_gaxeta = ret_arred(2 * self.ox - parede, 2 * self.oy - parede,
                                      raio - parede / 2)

    def base(self) -> Manifold:
        corpo = self.contorno.extrude(self.H)
        corpo -= self.cavidade.extrude(self.iz + 1).translate([0, 0, self.fundo])
        for (x, y) in self.orelhas:
            corpo -= cil(x, y, self.H - 16, 17, PILOTO_M3 / 2)
        if self.gaxeta:
            corpo -= faixa(self.linha_gaxeta, 2.0).extrude(3.0).translate([0, 0, self.H - 3.0])
        return corpo

    def tampa_campo(self) -> Manifold:
        """Tampa com saia anti-chuva e língua que comprime a gaxeta (posição de uso)."""
        H = self.H
        placa = self.contorno.offset(2.6, JoinType.Round, circular_segments=SEG)
        t = placa.extrude(3.0).translate([0, 0, H])
        saia = (placa - self.contorno.offset(0.6, JoinType.Round, circular_segments=SEG))
        t += saia.extrude(8.0).translate([0, 0, H - 8.0])
        t += faixa(self.linha_gaxeta, 1.2).extrude(1.5).translate([0, 0, H - 1.5])
        for (x, y) in self.orelhas:
            t -= cil(x, y, H - 1, 5, PASSANTE_M3 / 2)
        return t

    def tampa_casa(self) -> Manifold:
        """Tampa plana com aba de encaixe interna (posição de uso)."""
        H, e = self.H, 2.5
        t = self.contorno.extrude(e).translate([0, 0, H])
        aba = self.cavidade.offset(-FOLGA, JoinType.Round, circular_segments=SEG) - \
            self.cavidade.offset(-FOLGA - 1.6, JoinType.Round, circular_segments=SEG)
        t += aba.extrude(3.0).translate([0, 0, H - 3.0])
        for (x, y) in self.orelhas:
            t -= cil(x, y, H - 1, 5, PASSANTE_M3 / 2)
        return t

    def gaxeta_tpu(self) -> Manifold:
        return faixa(self.linha_gaxeta, 1.7).extrude(2.2)


def bloco_poste(x0, x1, y_parede, prof, z0, z1, fendas_z, sentido=+1) -> Manifold:
    """Bloco com canal em V (postes de 20–50 mm) e 2 fendas para abraçadeira.
    O bloco cresce a partir de y_parede no sentido +y (sentido=+1) ou -y."""
    s = sentido
    yb = y_parede + s * prof
    b = caixa(x0, x1, min(y_parede, yb), max(y_parede, yb), z0, z1)
    xc = (x0 + x1) / 2
    v = [(xc - 10, yb + s * 0.01), (xc, yb - s * 10), (xc + 10, yb + s * 0.01)]
    if s < 0:
        v = v[::-1]
    b -= prisma(v, z0 - 1, z1 + 1)
    for (za, zb) in fendas_z:  # fendas de 4 x 12 mm atravessando o bloco em X
        ya, yb2 = y_parede + s * 3, y_parede + s * 7
        b -= caixa(x0 - 1, x1 + 1, min(ya, yb2), max(ya, yb2), za, zb)
    return b


def suporte_nrf(xc, yc, z_base, altura) -> Manifold:
    """Bloco de apoio da placa NRF24 com fenda para abraçadeira de nylon."""
    b = caixa(xc - 6, xc + 6, yc - NRF_W / 2 - 2, yc + NRF_W / 2 + 2, z_base, z_base + altura)
    b -= caixa(xc - 2.5, xc + 2.5, yc - 20, yc + 20, z_base + altura - 4.5, z_base + altura - 2.0)
    return b


# ============================ NÓ DE CAMPO ===============================
def campo():
    cx = Caixa(ix=136, iy=120, iz=50, parede=4.0, fundo=3.0, raio=6.0, r_orelha=5.5, gaxeta=True)
    f, H = cx.fundo, cx.H
    base = cx.base()

    # Arduino Uno: lado do USB voltado para a parede esquerda, 40 mm de folga p/ o plugue
    ux0 = -cx.ix / 2 + 40 + 6.35
    uy0 = 4.0
    for (hx, hy) in UNO_FUROS:
        x, y = ux0 + hx, uy0 + hy
        base += cil(x, y, f - 0.5, UNO_STANDOFF + 0.5, 3.2)
        base -= cil(x, y, f - 1.5, UNO_STANDOFF + 3, PILOTO_M3 / 2)

    # Moldura de posicionamento da protoboard (frente-esquerda)
    px0, py0 = -cx.ix / 2 + 2, -cx.iy / 2 + 2
    px1, py1 = px0 + PROTO_L + 0.6, py0 + PROTO_W + 0.6
    moldura = caixa(px0 - 1.6, px1 + 1.6, py0 - 1.6, py1 + 1.6, f - 0.5, f + 1.5) - \
        caixa(px0, px1, py0, py1, f - 1, f + 2)
    base += moldura

    # NRF24 PA+LNA: frente-direita, conector SMA atravessando a parede direita
    nrf_y, nrf_h = -30.0, 25.0
    base += suporte_nrf(30.0, nrf_y, f - 0.5, nrf_h + 0.5)
    z_sma = f + nrf_h + 0.8
    xp = cx.ix / 2
    base -= cil_x(nrf_y, z_sma, xp - 1, xp + cx.parede + 1, NRF_SMA_FURO / 2)
    base -= cil_x(nrf_y, z_sma, xp - 1, xp + cx.parede - 1.6, 6.0)  # rebaixo: parede 1,6 mm

    # Entrada do cabo USB (parede esquerda, alinhada ao conector do Uno)
    usb_y, usb_z = uy0 + UNO_USB_Y, f + UNO_STANDOFF + 1.6 + 6.0
    base -= cil_x(usb_y, usb_z, -cx.ox - 1, -cx.ix / 2 + 1, 10.0)
    # Entrada do cabo do sensor (fundo) – serve prensa-cabo PG7/M12 ou passa-cabo
    base -= cil(-55, 10, -1, f + 2, 6.25)
    # Respiro/dreno contra condensação (cubra com tecido/tela)
    base -= cil(60, -56, -1, f + 2, 1.25)

    # Suporte para poste na parede traseira
    base += bloco_poste(-25, 25, cx.oy - 0.5, 22.5, 0, H - 10, [(6, 18), (25, 37)])

    tampa = cx.tampa_campo()
    return cx, base, tampa, dict(usb=(usb_y, usb_z), sma=(nrf_y, z_sma), uno=(ux0, uy0))


def passa_cabo(furo_d, parede, cabo_d) -> Manifold:
    """Metade de um passa-cabo bipartido (imprimir 2). Eixo Z = eixo do furo."""
    r = furo_d / 2
    m = cil(0, 0, 0, 2.0, r + 3.0)                          # aba externa
    m += cil(0, 0, 2.0, parede + 0.2, r - 0.15)             # corpo dentro da parede
    m += cil(0, 0, 2.0 + parede + 0.2, 1.4, r + 0.5, r - 0.4)  # trava cônica
    m -= cil(0, 0, -1, parede + 6, cabo_d / 2)
    metade = m ^ caixa(-50, 50, 0.15, 50, -5, 50)
    return para_mesa(metade.rotate([90, 0, 0]))


# ======================== ABRIGO DE RADIAÇÃO ============================
RO, RI, ESP_N = 45.0, 30.0, 2.0
TV = ESP_N * math.sqrt(2)   # espessura vertical da casca a 45°
PASSO = 14.0
N_PRATOS = 5
R_HASTE, ANG_HASTES = 38.0, (60, 180, 300)


def _hastes(z0, h):
    ms = []
    for a in ANG_HASTES:
        x, y = R_HASTE * math.cos(math.radians(a)), R_HASTE * math.sin(math.radians(a))
        ms.append((cil(x, y, z0, h, 3.5), cil(x, y, z0 - 1, h + 2, PASSANTE_M3 / 2)))
    return ms


def prato() -> Manifold:
    secao = poligono([(RO, TV), (RI, RO - RI + TV), (RI, RO - RI), (RO, 0)])  # anti-horário
    p = secao.revolve(128)
    for col, furo in _hastes(0, PASSO):
        p += col
    for col, furo in _hastes(0, PASSO):
        p -= furo
    return p


def topo_abrigo() -> Manifold:
    """Chapéu do abrigo com braço de fixação no poste e haste para o sensor (uso)."""
    rt = 32.0
    zt = (RO - rt) + TV
    secao = poligono([(RO, TV), (rt, zt), (0.0, zt), (0.0, RO - rt), (rt, RO - rt), (RO, 0)])
    c = secao.revolve(128)
    for col, _ in _hastes(0, zt):
        c += col
    # Braço + bloco do poste
    c += caixa(20, 77, -12, 12, zt - 10, zt)
    c += prisma([(42, zt - 10), (76, zt - 10), (76, zt - 36)], -4, 4).rotate([90, 0, 0])
    bloco = bloco_poste(-20, 20, 0, 20, zt - 46, zt, [(zt - 18, zt - 6), (zt - 40, zt - 28)])
    c += bloco.rotate([0, 0, -90]).translate([75.5, 0, 0])  # canal em V voltado p/ +X
    # Haste central + plaqueta para fixar a placa AHT20/BMP280 com abraçadeiras
    z_inf = RO - rt
    c += caixa(-4, 4, -4, 4, z_inf - 30, z_inf + 0.5)
    plaq = caixa(-12, 12, -1.5, 1.5, z_inf - 60, z_inf - 29)
    for zx in (z_inf - 36, z_inf - 54):
        for xx in (-8, 8):
            plaq -= caixa(xx - 2, xx + 2, -3, 3, zx - 1.2, zx + 1.2)
    c += plaq
    for _, furo in _hastes(0, zt):
        c -= furo
    return c


# ============================ GATEWAY CASA ==============================
def casa(variante):
    L, W = ESP32_VARIANTES[variante]
    cx = Caixa(ix=120, iy=70, iz=45, parede=2.5, fundo=2.5, raio=5.0, r_orelha=5.0, gaxeta=False)
    f = cx.fundo
    base = cx.base()
    yc = -12.0
    ex0 = -cx.ix / 2 + 1.5          # borda da placa do lado do USB
    # Trilho central sob a placa (os pinos ficam livres nas laterais)
    base += caixa(ex0 + 2.5, ex0 + L - 3, yc - 2, yc + 2, f - 0.5, f + ESP32_TRILHO)
    # Pinos-guia laterais e batente na ponta da antena
    hg = ESP32_TRILHO + 1.6 + 3.0
    for xg in (ex0 + 4, ex0 + L - 5):
        for s in (-1, 1):
            base += cil(xg, yc + s * (W / 2 + FOLGA / 2 + 1.5), f - 0.5, hg + 0.5, 1.5)
    base += cil(ex0 + L + FOLGA + 1.5, yc, f - 0.5, ESP32_TRILHO + 4.5, 1.5)
    # Recorte do micro-USB / USB-C
    base -= caixa(-cx.ox - 1, -cx.ix / 2 + 1, yc - 6.5, yc + 6.5, f + 3.5, f + 14)

    # NRF24 PA+LNA atrás à direita, SMA na parede direita
    ny, nh = 18.0, 20.0
    base += suporte_nrf(25.0, ny, f - 0.5, nh + 0.5)
    z_sma = f + nh + 0.8
    base -= cil_x(ny, z_sma, cx.ix / 2 - 1, cx.ox + 1, NRF_SMA_FURO / 2)

    # Ventilação: fendas verticais nas paredes frontal e traseira
    for x in range(-44, 45, 8):
        base -= caixa(x - 1, x + 1, -cx.oy - 1, -cx.iy / 2 + 1, f + 12, f + 32)  # frente
        base -= caixa(x - 1, x + 1, cx.iy / 2 - 1, cx.oy + 1, f + 12, f + 32)    # trás
    # Furos tipo "buraco de fechadura" para parede
    for x in (-40, 40):
        base -= cil(x, 3, -1, f + 2, 4.0)
        base -= caixa(x - 2, x + 2, 3, 9, -1, f + 1)
        base -= cil(x, 9, -1, f + 2, 2.0)

    tampa = cx.tampa_casa()
    # Janela fina (0,6 mm) sobre os LEDs do ESP32 – brilha em filamento claro
    tampa -= caixa(ex0 + 2, ex0 + 16, yc - 9, yc + 9, cx.H - 4, cx.H + 2.5 - 0.6)
    return cx, base, tampa


# ================================ MAIN ==================================
def main():
    cx_c, base_c, tampa_c, info = campo()
    salvar_stl(para_mesa(base_c), "campo_1_caixa_base")
    salvar_stl(para_mesa(tampa_c, virar=True), "campo_2_tampa")
    salvar_stl(para_mesa(cx_c.gaxeta_tpu()), "campo_3_gaxeta_TPU")
    salvar_stl(passa_cabo(20.0, cx_c.parede, 4.6), "campo_4_passa_cabo_USB_metade_x2")
    salvar_stl(passa_cabo(12.5, cx_c.fundo, 5.0), "campo_5_passa_cabo_sensor_metade_x2")
    salvar_stl(para_mesa(prato()), "campo_6_abrigo_prato_x5")
    salvar_stl(para_mesa(topo_abrigo(), virar=True), "campo_7_abrigo_topo")
    for var in ESP32_VARIANTES:
        cx_h, base_h, tampa_h = casa(var)
        salvar_stl(para_mesa(base_h), f"casa_1_caixa_base_esp32_{var}")
    salvar_stl(para_mesa(tampa_h, virar=True), "casa_2_tampa")
    return info


if __name__ == "__main__":
    main()
