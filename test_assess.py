import unittest
import pandas as pd
from assess import backtest
from verify import detail, number


class TestAnalisis(unittest.TestCase):
    def test_no_future_or_same_day_in_history(self):
        old = pd.Timestamp("2025-06-01", tz="UTC")
        cut = pd.Timestamp("2025-07-02", tz="UTC")

        def row(id, deadline, published, price):
            return dict(
                ocid=id,
                deadline=deadline,
                published=published,
                actual=price,
                offered_qty=100,
                method="Compra Directa",
                source="fuente",
            )

        d = pd.DataFrame(
            [row(str(i), old, old, 130) for i in range(8)]
            + [
                row("same", old, cut, 1000),
                row("future", old, cut + pd.Timedelta(days=1), 2500),
                row("target", cut, cut + pd.Timedelta(days=2), 142),
            ]
        )
        p = backtest(d)
        self.assertEqual(len(p), 1)
        self.assertEqual(p.iloc[0].known, 8)
        self.assertEqual(p.iloc[0].base, 130)
        self.assertEqual(p.iloc[0].model, 130)

    def test_published_price_preserves_decimals(self):
        self.assertAlmostEqual(number("UYU 1.024,6923"), 1024.6923)

    def test_catalog_code_does_not_imply_a4(self):
        h = """<div class="paginator-items"><span class="cod-art">Código 33672</span><span class="buy-item-title-small">Ítem 2</span><table class="features-table"><tr><td>Formato</td><td>OFICIO</td></tr><tr><td>Medida presentación</td><td>500 HOJA</td></tr></table><ul><li>Precio unitario sin impuestos:</li><li>$ 150,00</li><li>Cantidad:</li><li>20,00 UNIDAD</li></ul></div>"""
        self.assertEqual(detail(h)[0][1], "OFICIO")


if __name__ == "__main__":
    unittest.main()
