"""Regresiones de redondeo; copiar junto a assess.py y deliver.py.

Ejecutar: uv run pytest test_redondeo_monetario.py -v
No necesita otros módulos de test ni evalúa fórmulas Excel.
"""

from pathlib import Path
import subprocess
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import pandas as pd

import assess


def test_piso_130_se_redondea_hacia_arriba_y_se_usa_como_umbral(tmp_path):
    path = tmp_path / "README.md"
    path.write_text("<!-- findings:start -->\n<!-- findings:end -->", encoding="utf-8")
    # Incluye un precio entre el cociente exacto y el piso monetario.
    p = pd.DataFrame(
        {
            "actual": [152.94, 152.945, 152.95],
            "base": [160, 160, 160],
            "model": [155, 155, 155],
            "p25": [150, 150, 150],
            "p75": [160, 160, 160],
        }
    )
    audit = pd.DataFrame(
        [
            dict(
                stage=stage,
                unit="líneas",
                reason="fixture",
                input_count=3,
                discarded=0,
                output_count=3,
            )
            for stage in ["adjudicaciones", "renglones adjudicados"]
        ]
    )
    assess.update_findings(path, p, p, audit)
    line = next(
        line
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.startswith("| UYU 130 |")
    )
    assert line == "| UYU 130 | UYU 152.95 | 0 de 3 | 1 de 3 |"


def test_excel_b11_redondea_hacia_arriba_y_pide_recalculo(tmp_path):
    root = Path(__file__).resolve().parent
    subprocess.run(
        [sys.executable, str(root / "deliver.py"), str(tmp_path / "salida")],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with ZipFile(tmp_path / "salida" / "Cotizar-con-margen-ARCE.xlsx") as archive:
        sheet = ET.fromstring(archive.read("xl/worksheets/sheet1.xml"))
        formula = sheet.find(".//s:c[@r='B11']/s:f", ns).text
        assert (
            formula == 'IF(OR(COUNT(B6:B7)<2,B6<=0,B7<0,B7>=1),"",ROUNDUP(B6/(1-B7),2))'
        )
        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        assert workbook.find("s:calcPr", ns).get("fullCalcOnLoad") in {"1", "true"}
