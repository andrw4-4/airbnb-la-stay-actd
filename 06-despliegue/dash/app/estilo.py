"""Estilo común de las gráficas: limpio, sin grilla ni bordes, contexto en gris y un color para lo importante."""
import numpy as np
import plotly.graph_objects as go
from plotly.colors import sample_colorscale, unlabel_rgb

from tema import t

FUENTE = "Inter, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"


def base(fig: go.Figure, tema, altura=340, leyenda=False) -> go.Figure:
    c = t(tema)
    fig.update_layout(
        height=altura, margin=dict(l=8, r=18, t=34 if leyenda else 10, b=8),
        font=dict(family=FUENTE, size=12, color=c["texto_sec"]),
        hoverlabel=dict(bgcolor=c["hover_fondo"], bordercolor=c["linea"], font=dict(family=FUENTE, color=c["texto"], size=12)),
        showlegend=leyenda, legend=dict(orientation="h", yanchor="bottom", y=1.01, x=0, title_text="", font=dict(color=c["texto_sec"])),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", bargap=0.28, barcornerradius=4,
    )
    ejes = dict(showgrid=False, zeroline=False, linecolor=c["linea"], tickcolor=c["linea"], ticks="",
                tickfont=dict(color=c["texto_sec"]), title_font=dict(color=c["texto_ter"], size=12))
    fig.update_xaxes(**ejes)
    fig.update_yaxes(**ejes)
    return fig


def vacia(tema, mensaje="Sin anuncios con estos filtros", altura=300):
    fig = go.Figure()
    fig.add_annotation(text=mensaje, showarrow=False, font=dict(color=t(tema)["texto_ter"], size=14), x=0.5, y=0.5,
                       xref="paper", yref="paper")
    fig.update_xaxes(visible=False); fig.update_yaxes(visible=False)
    return base(fig, tema, altura)


def ejes_precio(eje, titulo="Precio por noche (USD)"):
    """Eje logarítmico de precio con etiquetas en dólares."""
    eje.update(type="log", title=titulo, tickvals=[50, 100, 200, 400, 800, 1600],
               ticktext=["$50", "$100", "$200", "$400", "$800", "$1.600"])


def usd(v):
    return f"${v:,.0f}".replace(",", ".")


def dec(v, n=2):
    return f"{v:.{n}f}".replace(".", ",")


def pct(v, signo=False):
    return f"{v:+.0f} %" if signo else f"{v:.0f} %"


def anotar_celdas(fig, z, x, y, textos, escala, zmin=None, zmax=None):
    """Escribe el valor de cada celda de un mapa de calor con texto claro u oscuro según el fondo."""
    zmin = np.nanmin(z) if zmin is None else zmin
    zmax = np.nanmax(z) if zmax is None else zmax
    for i, fila in enumerate(z):
        for j, v in enumerate(fila):
            if np.isnan(v) or not textos[i][j]:
                continue
            color = sample_colorscale(escala, [(v - zmin) / (zmax - zmin) if zmax > zmin else 0.5])[0]
            r, g, b = unlabel_rgb(color) if color.startswith("rgb") else tuple(int(color[k:k + 2], 16) for k in (1, 3, 5))
            claro = (0.299 * r + 0.587 * g + 0.114 * b) > 150
            fig.add_annotation(x=x[j], y=y[i], text=textos[i][j], showarrow=False,
                               font=dict(size=11, color="#21182f" if claro else "#ffffff"))
