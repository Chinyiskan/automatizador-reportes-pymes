"""Pruebas automatizadas del pipeline de limpieza y generación de reportes."""

import tempfile
import unittest
from pathlib import Path

from src.loader import load_local_files
from src.cleaner import clean_and_consolidate, _parse_currency
from main import run_pipeline


class TestReportAutomator(unittest.TestCase):
    def test_parse_currency_formats(self):
        self.assertEqual(_parse_currency("$ 180.000"), 180000.0)
        self.assertEqual(_parse_currency("COP 250.000"), 250000.0)
        self.assertEqual(_parse_currency("$250,000"), 250000.0)
        self.assertEqual(_parse_currency("180000.00"), 180000.0)
        self.assertEqual(_parse_currency(320000), 320000.0)

    def test_clean_and_consolidate_sample_data(self):
        datasets = load_local_files(Path("data/raw"))
        self.assertEqual(len(datasets), 5)

        df, audit = clean_and_consolidate(datasets)
        self.assertGreater(len(df), 30)
        self.assertEqual(audit["duplicados_eliminados"], 3)
        self.assertEqual(audit["pedidos_anulados_excluidos"], 3)
        self.assertEqual(audit["registros_invalidos_eliminados"], 1)
        self.assertEqual(audit["categorias_faltantes_completadas"], 1)
        self.assertTrue((df["cantidad"] > 0).all())
        self.assertTrue((df["total_venta"] > 0).all())

    def test_end_to_end_pipeline(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = run_pipeline(input_dir=Path("data/raw"), output_dir=Path(tmpdir))
            self.assertTrue(result["excel"].exists())
            self.assertTrue(result["pdf"].exists())


if __name__ == "__main__":
    unittest.main()
