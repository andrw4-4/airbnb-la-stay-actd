"""Temas claro y oscuro con la paleta del atardecer de la portada (validada para daltonismo)."""

TEMAS = {
    "oscuro": {
        "fondo": "#120c22", "superficie": "#1b1430", "texto": "#efeaf6", "texto_sec": "#b3a9c7", "texto_ter": "#8a7fa3",
        "linea": "#3a2f55", "contexto": "#4a3f63", "contexto_suave": "#2e2545",
        "series": ["#e0558f", "#c98a2e", "#4a90e6"],              # magenta, ámbar, azul
        "primario": "#e0558f", "secundario": "#c98a2e",
        "secuencial": [[0, "#2a1b45"], [0.35, "#7a2a6e"], [0.65, "#d04a6a"], [1, "#f6a23e"]],
        "divergente": [[0, "#4a90e6"], [0.5, "#2e2545"], [1, "#e0558f"]],
        "alertas": {"Opportunity to Charge More": "#4a90e6", "Competitive": "#2fb980", "Too High": "#ef5b5b"},
        "mapa": "carto-darkmatter", "hover_fondo": "#241a3d",
    },
    "claro": {
        "fondo": "#f7f5fa", "superficie": "#ffffff", "texto": "#21182f", "texto_sec": "#5d536f", "texto_ter": "#8b8199",
        "linea": "#e2dce9", "contexto": "#d5cfdd", "contexto_suave": "#efebf3",
        "series": ["#c2366f", "#e8a33d", "#2f7fd8"],
        "primario": "#c2366f", "secundario": "#e8a33d",
        "secuencial": [[0, "#f6eef5"], [0.35, "#e7a9c4"], [0.7, "#c2366f"], [1, "#4a1a5c"]],
        "divergente": [[0, "#2f7fd8"], [0.5, "#f1eef4"], [1, "#c2366f"]],
        "alertas": {"Opportunity to Charge More": "#2f7fd8", "Competitive": "#13915c", "Too High": "#d93b3b"},
        "mapa": "carto-positron", "hover_fondo": "#ffffff",
    },
}
TEMA_INICIAL = "claro"


def t(tema):
    return TEMAS.get(tema or TEMA_INICIAL, TEMAS[TEMA_INICIAL])
