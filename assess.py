"""Temporal backtest for verified ARCE paper awards. Run after extract and verify."""

import numpy as np
import pandas as pd
from pathlib import Path
from decimal import Decimal, ROUND_CEILING

START = "2025-07-01"
STOP = "2025-12-01"
MIN_HISTORY = 8
K = 10
WINDOW = 180


def normalize(a, t, return_audit=False):
    """Sequential, exclusive exclusions; aggregation boundaries use separate units."""
    audit = []

    def retain(frame, mask, stage, unit, reason):
        kept = frame.loc[mask].copy()
        audit.append(
            dict(
                stage=stage,
                unit=unit,
                reason=reason,
                input_count=len(frame),
                discarded=len(frame) - len(kept),
                output_count=len(kept),
            )
        )
        return kept

    a = a.copy()
    a = retain(
        a,
        (a["check"] == "matched")
        & (a["format"] == "A4")
        & (a["size"] == "500 HOJA")
        & a.presentation.isin(["PAQUETE", "RESMA"]),
        "adjudicaciones",
        "líneas",
        "producto no verificado comparable",
    )
    a = retain(
        a,
        ~a.duplicated(["ocid", "item", "award_id"], keep=False),
        "adjudicaciones",
        "líneas",
        "versión repetida de adjudicación",
    )
    a["published"] = pd.to_datetime(
        a.published, utc=True, format="mixed", errors="coerce"
    ).dt.normalize()
    a = retain(
        a,
        a[["ocid", "item", "award_id", "published"]].notna().all(axis=1),
        "adjudicaciones",
        "líneas",
        "identificador o publicación inválido",
    )
    for c in ["actual", "awarded_quantity"]:
        a[c] = pd.to_numeric(a[c], errors="coerce")
    a = retain(
        a,
        np.isfinite(a.actual)
        & np.isfinite(a.awarded_quantity)
        & (a.actual > 0)
        & (a.awarded_quantity > 0),
        "adjudicaciones",
        "líneas",
        "cantidad o precio inválido",
    )
    a["awarded_value"] = a.actual * a.awarded_quantity
    grouped = a.groupby(["ocid", "item"], as_index=False).agg(
        published=("published", "max"),
        awarded_quantity=("awarded_quantity", "sum"),
        awarded_value=("awarded_value", "sum"),
        source=("source", "first"),
    )
    grouped["actual"] = grouped.awarded_value / grouped.awarded_quantity
    grouped = retain(
        grouped,
        grouped.groupby("ocid").item.transform("nunique") == 1,
        "renglones adjudicados",
        "renglones agregados",
        "más de un ítem por proceso",
    )
    t = t.copy()
    for c in ["deadline", "snapshot"]:
        t[c] = pd.to_datetime(t[c], utc=True, format="mixed", errors="coerce")
    t["offered_qty"] = pd.to_numeric(t.offered_qty, errors="coerce")
    t = retain(
        t,
        t[["ocid", "item", "deadline", "snapshot"]].notna().all(axis=1),
        "llamados",
        "snapshots",
        "identificador o fecha inválida",
    )
    t = retain(
        t,
        np.isfinite(t.offered_qty) & (t.offered_qty > 0),
        "llamados",
        "snapshots",
        "cantidad solicitada inválida",
    )
    consistent = (
        (t.groupby("ocid").item.transform("nunique") == 1)
        & (t.groupby("ocid").deadline.transform("nunique") == 1)
        & (t.groupby("ocid").offered_qty.transform("nunique") == 1)
    )
    t = retain(
        t, consistent, "llamados", "snapshots", "ítem, fecha o cantidad cambiante"
    )
    t = retain(
        t,
        t.snapshot < t.deadline,
        "llamados",
        "snapshots",
        "snapshot no anterior al cierre",
    )
    t = t.sort_values("snapshot", kind="stable")
    t = retain(
        t,
        ~t.duplicated(["ocid", "item"], keep="last"),
        "llamados",
        "snapshots",
        "snapshot anterior redundante",
    )
    t["deadline"] = t.deadline.dt.normalize()
    # This stage begins with one row per award process, not source lines.
    grouped = retain(
        grouped, grouped.ocid.isin(t.ocid), "cruce", "procesos", "sin llamado elegible"
    )
    result = grouped.merge(
        t[["ocid", "deadline", "method", "offered_qty"]],
        on="ocid",
        validate="one_to_one",
    )
    result = retain(
        result,
        result.published >= result.deadline,
        "cruce",
        "procesos",
        "publicación anterior al cierre",
    )
    result = result.sort_values(["deadline", "ocid"])
    return (result, pd.DataFrame(audit)) if return_audit else result


def backtest(d):
    rows = []
    for it in d[(d.deadline >= START) & (d.deadline < STOP)].itertuples():
        h = d[d.published < it.deadline].copy()
        if len(h) < MIN_HISTORY:
            continue
        med = h.actual.median()
        x = h[h.published >= it.deadline - pd.Timedelta(days=WINDOW)].copy()
        x["distance"] = abs(np.log(x.offered_qty / it.offered_qty))
        peers = (
            x.sort_values(
                ["distance", "published", "ocid"], ascending=[True, False, True]
            ).head(K)
            if len(x) >= MIN_HISTORY
            else h
        )
        lo, hi = peers.actual.quantile([0.25, 0.75])
        rows.append(
            dict(
                ocid=it.ocid,
                deadline=it.deadline,
                publication=it.published,
                method=it.method,
                qty=it.offered_qty,
                actual=it.actual,
                base=med,
                model=peers.actual.median(),
                p25=lo,
                p75=hi,
                known=len(h),
                peers=len(peers),
                train_last=peers.published.max(),
                source=it.source,
            )
        )
    p = pd.DataFrame(rows)
    if not p.empty:
        assert (
            (p.train_last < p.deadline).all()
            and (p.publication >= p.deadline).all()
            and p.ocid.is_unique
        )
    return p


def chart_titles(n, base, model):
    trend = f"En {n} cierres: MAE alternativo de {model:.2f} UYU/resma"
    winner = "Volumen + recencia" if model < base else "Mediana histórica"
    reduction = (
        (1 - min(base, model) / max(base, model)) * 100 if max(base, model) else 0
    )
    return trend, f"{winner}: {reduction:.1f}% menos MAE\nen esta muestra"


def update_findings(path, d, p, audit, check=False):
    """Replace only the generated region, or fail without writing if stale."""
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    start, end = "<!-- findings:start -->", "<!-- findings:end -->"
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError("Se requiere un par único de marcadores de hallazgos")
    before, tail = text.split(start)
    _, after = tail.split(end)
    lines = [
        "## Hallazgos reproducidos",
        "",
        f"Muestra comparable: **{len(d)} procesos**; prueba temporal: **{len(p)} procesos**.",
    ]
    if not p.empty:
        base, model = [(p[c] - p.actual).abs().mean() for c in ["base", "model"]]
        lines += [
            "",
            f"MAE histórico: **{base:.2f} UYU/resma**. MAE volumen + recencia: **{model:.2f} UYU/resma**.",
            f"Reducción en esta muestra: **{(1 - model / base) * 100:.2f}%**."
            if base
            else "Referencia sin error; reducción relativa no definida.",
            f"Entre P25 y P75: **{int(p.actual.between(p.p25, p.p75).sum())} de {len(p)}**. No es un intervalo calibrado.",
            "",
            "| Costo ilustrativo | Piso con margen 15% | Bajo costo | Compatible con margen |",
            "|---|---:|---:|---:|",
        ]
        actual_money = p.actual.map(lambda value: Decimal(str(value)))
        for cost in [105, 120, 130]:
            cost_money = Decimal(str(cost))
            floor = (cost_money / Decimal("0.85")).quantize(
                Decimal("0.01"), rounding=ROUND_CEILING
            )
            lines.append(
                f"| UYU {cost} | UYU {floor:.2f} | {int((actual_money < cost_money).sum())} de {len(p)} | {int((actual_money >= floor).sum())} de {len(p)} |"
            )
    lines += [
        "",
        "### Trazabilidad de descartes",
        "",
        "Cada fila aplica al saldo de la anterior **dentro de su etapa**. No sumar unidades diferentes. La agregación de proveedores en un renglón no es un descarte.",
    ]
    lines += [
        "",
        f"Puente de unidades: {audit.loc[audit.stage == 'adjudicaciones', 'output_count'].iloc[-1]} líneas elegibles se agregan en {audit.loc[audit.stage == 'renglones adjudicados', 'input_count'].iloc[0]} renglones (no es pérdida de datos); luego quedan {audit.loc[audit.stage == 'renglones adjudicados', 'output_count'].iloc[-1]} renglones de procesos con ítem único antes del cruce.",
    ]
    lines += [
        "",
        "| Etapa | Unidad | Motivo | Entrada | Descarte | Salida |",
        "|---|---|---|---:|---:|---:|",
    ]
    for r in audit.itertuples():
        lines.append(
            f"| {r.stage} | {r.unit} | {r.reason} | {r.input_count} | {r.discarded} | {r.output_count} |"
        )
    lines += [
        "",
        "El cruce comienza con un renglón por proceso de adjudicación elegible. Los snapshots no se suman a los procesos. Costos y margen son escenarios: no observamos costos reales ni ofertas perdedoras.",
    ]
    updated = before + start + "\n" + "\n".join(lines) + "\n" + end + after
    if check:
        if text != updated:
            raise ValueError(
                "Hallazgos desactualizados: ejecutar uv run python assess.py"
            )
    else:
        path.write_text(updated, encoding="utf-8")


def report():
    a = pd.read_csv("checked_awards.csv", dtype={"item": str})
    t = pd.read_csv("raw_tenders.csv", dtype={"item": str})
    d, audit = normalize(a, t, return_audit=True)
    p = backtest(d)
    import sys

    check = "--check" in sys.argv
    update_findings("README.md", d, p, audit, check=check)
    if not check:
        audit.to_csv("discard_audit.csv", index=False)
        d.to_csv("verified_sample.csv", index=False)
        p.to_csv("backtest.csv", index=False)
    print(
        "verificación exacta / comparables con fechas / prueba:",
        len(
            a.query(
                "check == 'matched' and format == 'A4' and size == '500 HOJA' and presentation in ['PAQUETE','RESMA']"
            )
        ),
        len(d),
        len(p),
    )
    if p.empty:
        return
    for c in ["base", "model"]:
        print("MAE", c, (p[c] - p.actual).abs().mean())
    print(
        "inside",
        p.actual.between(p.p25, p.p75).sum(),
        "N",
        len(p),
        "range calendar",
        p.deadline.min(),
        p.deadline.max(),
    )
    print("methods", p.method.value_counts().to_dict())
    print(
        p[["ocid", "deadline", "qty", "actual", "base", "model", "p25", "p75"]]
        .round(2)
        .to_string(index=False)
    )


if __name__ == "__main__":
    report()
