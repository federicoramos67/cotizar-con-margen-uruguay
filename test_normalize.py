import pandas as pd
import pytest

from assess import normalize


def frames():
    awards = pd.DataFrame(
        [
            dict(
                ocid=str(i),
                item="1",
                award_id="a",
                published=date,
                awarded_quantity=10.0,
                actual=100.0,
                source="fuente",
                check="matched",
                format="A4",
                size="500 HOJA",
                presentation="RESMA",
            )
            for i, date in enumerate(["2025-07-03", "2025-07-04T12:00:00Z"])
        ]
    )
    tenders = pd.DataFrame(
        [
            dict(
                ocid=str(i),
                item="1",
                snapshot="2025-06-01",
                deadline=date,
                offered_qty=10,
                method="Compra Directa",
            )
            for i, date in enumerate(["2025-07-01", "2025-07-02T10:00:00Z"])
        ]
    )
    return awards, tenders


def test_mixed_iso_dates_keep_both_processes():
    awards, tenders = frames()
    result = normalize(awards, tenders)
    assert result.ocid.tolist() == ["0", "1"]
    assert result.actual.tolist() == [100, 100]


def test_invalid_quantity_is_discarded_with_reconciled_audit():
    awards, tenders = frames()
    awards.loc[0, "awarded_quantity"] = 0
    result, audit = normalize(awards, tenders, return_audit=True)
    assert result.ocid.tolist() == ["1"]
    stage = audit[audit.stage == "adjudicaciones"]
    assert stage.input_count.iloc[0] == len(awards)
    assert stage.discarded.sum() + stage.output_count.iloc[-1] == len(awards)
    assert (
        stage.loc[stage.reason == "cantidad o precio inválido", "discarded"].item() == 1
    )


@pytest.mark.parametrize(
    "column,value", [("deadline", "2025-08-01"), ("item", "2"), ("offered_qty", 11)]
)
def test_changing_tender_is_excluded(column, value):
    a, t = frames()
    extra = t.iloc[[0]].copy()
    extra[column] = value
    result = normalize(a, pd.concat([t, extra]))
    assert result.ocid.tolist() == ["1"]


@pytest.mark.parametrize(
    "column,value",
    [("awarded_quantity", -1), ("actual", float("inf")), ("published", "invalid")],
)
def test_invalid_awards_are_excluded(column, value):
    a, t = frames()
    a.loc[0, column] = value
    assert normalize(a, t).ocid.tolist() == ["1"]


def test_duplicate_versions_exclude_every_version():
    a, t = frames()
    a = pd.concat([a, a.iloc[[0]]])
    assert normalize(a, t).ocid.tolist() == ["1"]


def test_duplicate_version_with_invalid_date_cannot_leave_valid_version():
    a, t = frames()
    extra = a.iloc[[0]].copy()
    extra["published"] = "invalid"
    assert normalize(pd.concat([a, extra]), t).ocid.tolist() == ["1"]


def test_weighted_suppliers_are_not_counted_as_losses():
    a, t = frames()
    extra = a.iloc[[0]].copy()
    extra["award_id"] = "b"
    extra["actual"] = 200
    extra["awarded_quantity"] = 30
    d, audit = normalize(pd.concat([a, extra]), t, return_audit=True)
    assert d.loc[d.ocid == "0", "actual"].item() == 175
    assert audit.discarded.sum() == 0
    for _, stage in audit.groupby("stage", sort=False):
        assert (
            stage.input_count.iloc[0]
            == stage.discarded.sum() + stage.output_count.iloc[-1]
        )


def test_checked_in_csv_regression():
    from assess import backtest

    a = pd.read_csv("checked_awards.csv", dtype={"item": str})
    t = pd.read_csv("raw_tenders.csv", dtype={"item": str})
    d, audit = normalize(a, t, return_audit=True)
    p = backtest(d)
    assert len(d) == 43
    assert len(p) == 16
    assert (p.base - p.actual).abs().mean() == pytest.approx(21.9163125)
    assert (p.model - p.actual).abs().mean() == pytest.approx(16.70675)
    for _, stage in audit.groupby("stage", sort=False):
        assert (
            stage.input_count.iloc[0]
            == stage.discarded.sum() + stage.output_count.iloc[-1]
        )


def test_late_snapshot_cannot_hide_changed_deadline():
    a, t = frames()
    extra = t.iloc[[0]].copy()
    extra["deadline"] = "2025-06-15"
    extra["snapshot"] = "2025-06-20"
    result = normalize(a, pd.concat([t, extra]))
    assert result.ocid.tolist() == ["1"]
