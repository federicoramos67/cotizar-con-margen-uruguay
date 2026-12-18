"""Render a private portfolio workbook and a chart from the backtest outputs."""

import pandas as pd
import numpy as np
import xlsxwriter
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path
import sys
from assess import chart_titles

dest = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
dest.mkdir(exist_ok=True, parents=True)
p = pd.read_csv("backtest.csv")
d = pd.read_csv("verified_sample.csv")
n = len(p)
assert n > 0
for k in ("base", "model"):
    p["err_" + k] = (p[k] - p.actual).abs()
base, mod = [p["err_" + k].mean() for k in ("base", "model")]
inside = int(p.actual.between(p.p25, p.p75).sum())
ref = d.actual.median()
lo, hi = d.actual.quantile([0.25, 0.75])
win = "Mediana histórica" if base <= mod else "Volumen + recencia"
dark = "#11243A"
aqua = "#087F74"
gold = "#BB622D"
muted = "#52657B"
fig, axes = plt.subplots(
    1, 2, figsize=(11.8, 4.8), gridspec_kw={"width_ratios": [2.4, 1]}
)
fig.patch.set_facecolor("#F7FAFC")
for ax in axes:
    ax.set_facecolor("#F7FAFC")
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.grid(axis="y", alpha=0.17)
    ax.set_axisbelow(True)
ax = axes[0]
x = np.arange(n)
ax.plot(x, p.actual, marker="o", ms=5, color=dark, label="Adjudicado")
ax.plot(x, p.base, color=aqua, ls="--", label="Mediana histórica")
ax.plot(x, p.model, color=gold, ls=":", lw=2.2, label="Volumen + recencia")
trend_title, error_title = chart_titles(n, base, mod)
ax.set_title(trend_title, loc="left", fontweight="bold", fontsize=11)
ax.set_ylabel("UYU por resma, sin IVA")
ax.set_xlabel("Llamados ordenados por fecha de cierre")
ax.set_xticks(np.arange(0, n, max(1, n // 9)), np.arange(1, n + 1, max(1, n // 9)))
ax.legend(frameon=False, fontsize=9, loc="upper left")
ax = axes[1]
bars = ax.bar(
    ["Mediana\nhistórica", "Volumen\n+ recencia"],
    [base, mod],
    color=[aqua, gold],
    width=0.57,
)
ax.bar_label(
    bars,
    labels=[f"${base:.1f}", f"${mod:.1f}"],
    padding=5,
    color=dark,
    fontweight="bold",
)
ax.set_ylim(0, max(base, mod) * 1.25 + 1)
ax.set_title(error_title, loc="left", fontweight="bold", fontsize=10)
fig.suptitle(
    "Cotizar con margen | Papel A4 en compras públicas",
    x=0.07,
    ha="left",
    fontsize=17,
    fontweight="bold",
    color=dark,
)
fig.text(
    0.07,
    0.03,
    f"{n} cierres evaluados · ARCE 2025 · Una observación por proceso · Menor error es mejor",
    color=muted,
    fontsize=9,
)
fig.tight_layout(rect=[0.035, 0.075, 0.99, 0.86])
fig.savefig(dest / "Validacion-ARCE.png", dpi=160)
plt.close(fig)
with xlsxwriter.Workbook(
    dest / "Cotizar-con-margen-ARCE.xlsx",
    {"strings_to_formulas": False, "strings_to_urls": False},
) as w:
    title = w.add_format(
        {
            "bold": True,
            "font_size": 21,
            "font_color": "white",
            "bg_color": dark,
            "valign": "vcenter",
        }
    )
    subtitle = w.add_format(
        {"bold": True, "font_size": 11, "font_color": aqua, "text_wrap": True}
    )
    header = w.add_format(
        {"bold": True, "font_color": "white", "bg_color": dark, "text_wrap": True}
    )
    wrap = w.add_format({"text_wrap": True, "valign": "vcenter", "font_color": dark})
    num = w.add_format({"num_format": '"UYU " #,##0.00', "font_color": dark})
    integer = w.add_format({"num_format": "#,##0", "font_color": dark})
    pct = w.add_format({"num_format": "0.0%"})
    editable = w.add_format(
        {"font_color": "#075AAA", "bg_color": "#E7F1FF", "num_format": "#,##0.00"}
    )
    editable_pct = w.add_format(
        {"font_color": "#075AAA", "bg_color": "#E7F1FF", "num_format": "0.0%"}
    )
    hyperlink = w.add_format({"font_color": "#075AAA", "underline": True})
    sh = w.add_worksheet("Decisión")
    sh.hide_gridlines(2)
    sh.set_column("A:A", 43)
    sh.set_column("B:B", 25)
    sh.set_column("C:C", 62)
    sh.merge_range("A1:C2", "Cotizar con margen | Uruguay", title)
    sh.merge_range(
        "A3:C3", "Papel A4 · 75 g/m² · resma de 500 hojas · UYU sin IVA", subtitle
    )
    data = [
        (
            "Costo total por resma",
            "",
            "Ingresá tu costo, con entrega, financiación y otros costos pertinentes.",
        ),
        (
            "Margen sobre el precio de venta",
            "",
            "Ingresá un objetivo menor a 100%; no es un recargo sobre el costo.",
        ),
        (
            "Precio de referencia histórico",
            ref,
            "Mediana de la muestra validada. No es un pronóstico vigente.",
        ),
        ("Cuartil bajo (P25)", lo, "Referencia descriptiva del 25% inferior."),
        ("Cuartil alto (P75)", hi, "Referencia descriptiva del 25% superior."),
        (
            "Precio mínimo para tu margen",
            "",
            "Costo total dividido entre (1 − margen objetivo).",
        ),
        (
            "Lectura",
            "",
            "Superar el cuartil alto no implica perder: indica menor respaldo histórico para ese precio.",
        ),
    ]
    for i, (label, val, note) in enumerate(data, 5):
        sh.set_row(i, 31)
        sh.write(i, 0, label, wrap)
        sh.write(i, 2, note, wrap)
        if i == 5:
            sh.write_blank(i, 1, None, editable)
        elif i == 6:
            sh.write_blank(i, 1, None, editable_pct)
        elif isinstance(val, (int, float, np.floating)):
            sh.write_number(i, 1, float(val), num)
    sh.data_validation("B6", {"validate": "decimal", "criteria": ">", "value": 0})
    sh.data_validation(
        "B7",
        {"validate": "decimal", "criteria": "between", "minimum": 0, "maximum": 0.9999},
    )
    sh.write_formula(
        "B11",
        '=IF(OR(COUNT(B6:B7)<2,B6<=0,B7<0,B7>=1),"",ROUNDUP(B6/(1-B7),2))',
        num,
        "",
    )
    sh.write_formula(
        "B12",
        '=IF(B11="","Completá los campos",IF(B11>B10,"Fuera del rango",IF(B11>B8,"Validá antes de cotizar","Vale la pena evaluar")))',
        wrap,
        "Completá los campos",
    )
    sh.merge_range(
        "A15:C16",
        "Esta herramienta no predice adjudicación ni garantiza rentabilidad. La comparación no refleja costos, oferentes perdedores ni condiciones actuales de entrega.",
        wrap,
    )
    sh = w.add_worksheet("Validación")
    sh.hide_gridlines(2)
    sh.set_column("A:A", 28)
    sh.set_column("B:D", 20)
    sh.set_column("E:J", 18)
    sh.merge_range("A1:J2", "Prueba con datos posteriores", title)
    sh.write("A4", "Regla con menor error", header)
    sh.merge_range("B4:D4", win, subtitle)
    for i, (label, v, fmt) in enumerate(
        [
            ("Casos evaluados", n, integer),
            ("MAE: mediana histórica (MAE)", base, num),
            ("MAE: volumen + recencia (MAE)", mod, num),
            ("Dentro del rango P25–P75", inside / n, pct),
        ],
        5,
    ):
        sh.write(i, 0, label, wrap)
        sh.set_row(i, 27)
        sh.write_number(i, 1, v, fmt)
    sh.insert_image(
        "A12", str(dest / "Validacion-ARCE.png"), {"x_scale": 0.53, "y_scale": 0.53}
    )

    def table(name, frame, labels):
        ws = w.add_worksheet(name)
        ws.hide_gridlines(2)
        ws.freeze_panes(1, 2)
        ws.set_row(0, 28)
        for i, (key, label) in enumerate(labels):
            ws.write(0, i, label, header)
            ws.set_column(i, i, 25 if key != "source" else 24)
            for j, v in enumerate(frame[key], 1):
                if key == "source":
                    ws.write_url(j, i, v, hyperlink, "Ver ficha de ARCE")
                elif key in {"deadline", "published", "publication", "train_last"}:
                    ws.write(j, i, v[:10])
                elif isinstance(v, (float, int, np.number)):
                    ws.write_number(
                        j,
                        i,
                        float(v),
                        num
                        if key
                        in [
                            "actual",
                            "base",
                            "model",
                            "p25",
                            "p75",
                            "err_base",
                            "err_model",
                        ]
                        else integer,
                    )
                else:
                    ws.write(j, i, str(v))
        ws.autofilter(0, 0, len(frame), len(labels) - 1)

    table(
        "Casos de prueba",
        p,
        [
            (k, v)
            for k, v in [
                ("ocid", "Proceso"),
                ("deadline", "Cierre"),
                ("publication", "Publicación resultado"),
                ("method", "Procedimiento"),
                ("qty", "Cantidad solicitada"),
                ("actual", "Precio adjudicado"),
                ("base", "Mediana histórica"),
                ("model", "Volumen + recencia"),
                ("p25", "P25"),
                ("p75", "P75"),
                ("train_last", "Último dato usado"),
                ("source", "Fuente"),
            ]
        ],
    )
    table(
        "Muestra verificada",
        d,
        [
            ("ocid", "Proceso"),
            ("deadline", "Cierre"),
            ("published", "Publicación resultado"),
            ("method", "Procedimiento"),
            ("offered_qty", "Cantidad solicitada"),
            ("awarded_quantity", "Cantidad adjudicada"),
            ("actual", "Precio adjudicado"),
            ("source", "Fuente"),
        ],
    )
    sh = w.add_worksheet("Método")
    sh.hide_gridlines(2)
    sh.set_column("A:A", 31)
    sh.set_column("B:B", 104)
    sh.merge_range("A1:B2", "Qué se puede afirmar", title)
    for i, (label, note) in enumerate(
        [
            (
                "Fuente",
                "ARCE, OCDS 2025 y fichas oficiales de adjudicación. Código 33672; solo coincidencias verificadas A4 / 500 hojas / 75 g/m².",
            ),
            (
                "Comparabilidad",
                "Se cruza por proceso solo cuando se identifica un único renglón del código en el llamado y uno entre las adjudicaciones verificadas. Si adjudica a varios proveedores en ese renglón, se usa el precio medio ponderado por cantidad.",
            ),
            (
                "Corte temporal",
                "Cierres de julio a noviembre de 2025; se entrena para cada llamado usando únicamente adjudicaciones publicadas en días anteriores al cierre. Se exigen ocho antecedentes. No se usan datos de diciembre para predecir noviembre.",
            ),
            (
                "Reglas",
                "Base: mediana de toda la historia disponible. Alternativa: mediana de hasta diez procesos con cantidades solicitadas cercanas en los 180 días anteriores; si la ventana tiene menos de ocho, vuelve a la historia disponible. El rango P25–P75 describe esos comparables, no es un intervalo calibrado.",
            ),
            (
                "Sesgo y límites",
                "Se observan adjudicaciones publicadas en 2025 y accesibles. No se observan el costo del proveedor, todos los llamados sin adjudicar ni el precio de mercado actual. Muestra pequeña; no mide ganancias, ni tasas de éxito, ni causa cambios en precios. No se ajusta por inflación o modalidad.",
            ),
            (
                "Decisión",
                "Si el costo total obliga a cotizar por encima del rango, validá comparables actuales, volumen y condiciones antes de ofertar. El tablero no sustituye la lectura del pliego.",
            ),
        ],
        4,
    ):
        sh.set_row(i, 56)
        sh.write(i, 0, label, header)
        sh.write(i, 1, note, wrap)
    sh.write_url(
        "B12",
        "https://catalogodatos.gub.uy/dataset/arce-datos-historicos-de-compras",
        hyperlink,
        "Descargar datos históricos de ARCE",
    )
print(
    dict(
        cases=n,
        base_MAE=base,
        model_MAE=mod,
        within=inside,
        ref=ref,
        p25=lo,
        p75=hi,
        winner=win,
    )
)
