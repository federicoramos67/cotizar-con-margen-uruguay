import pandas as pd
import pytest

import assess
from test_normalize import frames


def test_generated_findings_are_idempotent_and_detect_stale():
    from pathlib import Path
    from uuid import uuid4

    tmp_path = Path("logs/test-fixtures") / uuid4().hex
    tmp_path.mkdir(parents=True)
    awards, tenders = frames()
    d, audit = assess.normalize(awards, tenders, return_audit=True)
    p = pd.DataFrame([dict(actual=100, base=120, model=110, p25=90, p75=120)])
    path = tmp_path / "README.md"
    path.write_text(
        "Intro\n<!-- findings:start -->\nstale\n<!-- findings:end -->\nFin\n",
        encoding="utf-8",
    )
    assess.update_findings(path, d, p, audit)
    first = path.read_bytes()
    assert b"20.00 UYU/resma" in first
    assess.update_findings(path, d, p, audit)
    assert path.read_bytes() == first
    assess.update_findings(path, d, p, audit, check=True)
    p.loc[0, "model"] = 105
    with pytest.raises(ValueError, match="desactualizados"):
        assess.update_findings(path, d, p, audit, check=True)
    assert path.read_bytes() == first


def test_chart_titles_state_measured_result_not_universal_claim():
    trend, error = assess.chart_titles(16, 21.9163125, 16.70675)
    assert "16" in trend
    assert "23.8%" in error
    assert "esta muestra" in error
    assert "histórica" in assess.chart_titles(2, 10, 20)[1]


def test_generated_discard_table_has_single_header(tmp_path):
    a, t = frames()
    d, audit = assess.normalize(a, t, return_audit=True)
    p = pd.DataFrame([dict(actual=100, base=120, model=110, p25=90, p75=120)])
    path = tmp_path / "README.md"
    path.write_text(
        "<!-- findings:start -->\n<!-- findings:end -->\n", encoding="utf-8"
    )
    assess.update_findings(path, d, p, audit)
    text = path.read_text(encoding="utf-8")
    assert text.count("| Etapa | Unidad | Motivo | Entrada | Descarte | Salida |") == 1
