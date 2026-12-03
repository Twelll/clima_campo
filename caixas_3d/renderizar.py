"""Gera imagens de prévia (PNG) das montagens. Requer matplotlib."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

import gerar_caixas as g

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "previas")
LUZ = np.array([0.4, -0.6, 0.8]) / np.linalg.norm([0.4, -0.6, 0.8])


def tris(m):
    me = m.to_mesh()
    v = np.asarray(me.vert_properties)[:, :3]
    return v[np.asarray(me.tri_verts)]


def desenhar(ax, m, cor, alfa=1.0):
    t = tris(m)
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    k = 0.35 + 0.65 * np.clip(n @ LUZ, 0, 1)
    cores = np.clip(np.outer(k, np.array(matplotlib.colors.to_rgb(cor))), 0, 1)
    pc = Poly3DCollection(t, facecolors=np.c_[cores, np.full(len(t), alfa)], linewidths=0)
    ax.add_collection3d(pc)
    return t.reshape(-1, 3)


def figura(partes, nome, titulo, elev=24, azim=-58, N=1100):
    """Rasterização ortográfica com z-buffer (sombreamento plano + contornos)."""
    a, e = np.radians(azim), np.radians(elev)
    # base da câmera: direita, cima, direção de visão
    fwd = -np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    dir_ = np.array([-np.sin(a), np.cos(a), 0.0])
    up = np.cross(dir_, fwd)
    luz = -fwd * 0.6 + up * 0.5 + dir_ * 0.3
    luz /= np.linalg.norm(luz)
    todos = [(tris(m), np.array(matplotlib.colors.to_rgb(c))) for (m, c, _a) in partes]
    pts = np.vstack([t.reshape(-1, 3) for t, _ in todos])
    P = np.c_[pts @ dir_, pts @ up]
    lo, hi = P.min(0), P.max(0)
    esc = (N * 0.9) / (hi - lo).max()
    off = (np.array([N, N]) - (hi - lo) * esc) / 2
    img = np.ones((N, N, 3)); zb = np.full((N, N), np.inf); idb = np.full((N, N), -1)
    tid = 0
    for t, cor in todos:
        sx = (t @ dir_ - lo[0]) * esc + off[0]
        sy = N - ((t @ up - lo[1]) * esc + off[1])
        sz = t @ fwd
        nrm = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
        nrm[(nrm @ fwd) > 0] *= -1  # vira para a câmera
        k = 0.30 + 0.70 * np.clip(nrm @ luz, 0, 1)
        for i in range(len(t)):
            x0, x1 = int(max(sx[i].min(), 0)), int(min(np.ceil(sx[i].max()), N - 1))
            y0, y1 = int(max(sy[i].min(), 0)), int(min(np.ceil(sy[i].max()), N - 1))
            if x1 < x0 or y1 < y0:
                continue
            X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            (ax_, bx, cx_), (ay, by, cy) = sx[i], sy[i]
            d = (by - cy) * (ax_ - cx_) + (cx_ - bx) * (ay - cy)
            if abs(d) < 1e-9:
                continue
            w0 = ((by - cy) * (X - cx_) + (cx_ - bx) * (Y - cy)) / d
            w1 = ((cy - ay) * (X - cx_) + (ax_ - cx_) * (Y - cy)) / d
            w2 = 1 - w0 - w1
            m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not m.any():
                continue
            z = w0 * sz[i, 0] + w1 * sz[i, 1] + w2 * sz[i, 2]
            sub = zb[y0:y1 + 1, x0:x1 + 1]
            m &= z < sub
            sub[m] = z[m]
            img[y0:y1 + 1, x0:x1 + 1][m] = cor * k[i]
            idb[y0:y1 + 1, x0:x1 + 1][m] = tid
        tid += 1
    # contornos de silhueta/entre peças e quebras de profundidade
    borda = np.zeros((N, N), bool)
    zf = np.where(np.isinf(zb), 1e9, zb)
    for ax_ in (0, 1):
        dz = np.abs(np.diff(zf, axis=ax_)) > 2.0
        di = np.diff(idb, axis=ax_) != 0
        b = dz | di
        if ax_ == 0:
            borda[1:] |= b
        else:
            borda[:, 1:] |= b
    img[borda] *= 0.25
    fig = plt.figure(figsize=(N / 130, N / 130 + 0.4), dpi=130)
    ax = fig.add_axes([0, 0, 1, 0.94]); ax.imshow(img); ax.set_axis_off()
    fig.suptitle(titulo, fontsize=13)
    os.makedirs(PASTA, exist_ok=True)
    fig.savefig(os.path.join(PASTA, nome + ".png"), facecolor="white")
    plt.close(fig)
    print("ok", nome)


def placa(x0, x1, y0, y1, z0, h, cor):
    return (g.caixa(x0, x1, y0, y1, z0, z0 + h), cor, 1.0)


def main():
    cx, base, tampa, info = g.campo()
    ux, uy = info["uno"]; f = cx.fundo
    internos = [
        placa(ux, ux + g.UNO_L, uy, uy + g.UNO_W, f + 6, 1.6, "#1f6fb2"),            # Uno
        placa(-66, 16.5, -58, -3.5, f, 8.5, "#eeeeee"),                                # protoboard
        placa(21, 62, -38, -22, f + 25, 1.6, "#222222"),                               # NRF
        (g.cil_x(-30, f + 25.8, 62, 82, 3.2), "#d4af37", 1.0),                         # SMA
        (g.cil_x(-30, f + 25.8, 82, 90, 5) + g.cil(86, -30, f + 25.8, 95, 4.5), "#333333", 1.0),  # antena
    ]
    abrigo = [(g.prato().translate([-140, 0, -g.PASSO * (k + 1)]), "#f4f4f4", 1.0)
              for k in range(g.N_PRATOS)]
    abrigo.append((g.topo_abrigo().translate([-140, 0, 0]), "#e6e6e6", 1.0))
    figura([(base, "#7a8f5a", 1.0), *internos,
            (tampa.translate([0, 0, 70]), "#8fa86a", 1.0)],
           "campo_caixa_explodida", "Nó de campo – caixa (tampa explodida)")
    figura([(base, "#7a8f5a", 1.0), *internos], "campo_caixa_interior",
           "Nó de campo – layout interno (Uno, protoboard, NRF24)", elev=55, azim=-70)
    figura(abrigo, "campo_abrigo_radiacao", "Abrigo de radiação – AHT20/BMP280", elev=12, azim=-35)
    figura([(base, "#7a8f5a", 1.0), (tampa, "#8fa86a", 1.0)], "campo_caixa_traseira",
           "Nó de campo – fixação no poste (traseira)", elev=20, azim=120)

    cxh, bh, th = g.casa("30pinos")
    L, W = g.ESP32_VARIANTES["30pinos"]; ex0 = -cxh.ix / 2 + 1.5; fh = cxh.fundo
    int_h = [
        placa(ex0, ex0 + L, -12 - W / 2, -12 + W / 2, fh + 6, 1.6, "#202020"),
        placa(ex0 + L - 18, ex0 + L - 1, -21, -3, fh + 7.6, 3.2, "#c0c0c0"),
        placa(16, 54, 10, 26, fh + 20, 1.6, "#222222"),
        (g.cil_x(18, fh + 20.8, 54, 70, 3.2), "#d4af37", 1.0),
    ]
    figura([(bh, "#3d5a80", 1.0), *int_h, (th.translate([0, 0, 60]), "#5a7bb0", 1.0)],
           "casa_caixa_explodida", "Gateway de casa – ESP32 + NRF24 (tampa explodida)")
    figura([(bh, "#3d5a80", 1.0), *int_h], "casa_caixa_interior",
           "Gateway de casa – layout interno", elev=55, azim=-70)


if __name__ == "__main__":
    main()
