import unittest
from unittest.mock import patch
import sys
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path

# Load the Windows .pyw script without starting its GUI.
loader = SourceFileLoader('bitcoin', str(Path(__file__).resolve().parents[1] / 'bitcoin.pyw'))
spec = spec_from_loader(loader.name, loader)
bitcoin = module_from_spec(spec)
sys.modules[loader.name] = bitcoin
loader.exec_module(bitcoin)
from bitcoin import coinbase, kraken, get_quote, make_quote, Quote


class MarketTests(unittest.TestCase):
    @patch('bitcoin.fetch_json', return_value={'last': '110', 'open': '100'})
    def test_coinbase(self, mock):
        self.assertAlmostEqual(coinbase().change, 10)

    @patch('bitcoin.fetch_json', return_value={'error': [], 'result': {'XXBTZUSD': {'c': ['90'], 'o': '100'}}})
    def test_kraken(self, mock):
        self.assertAlmostEqual(kraken().change, -10)
        self.assertEqual(kraken().period, 'UTC day')

    def test_invalid_prices(self):
        for value in ('nan', 'inf', '0', '-1', True, None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                make_quote(value, 100, 'test', '24h')

    @patch('bitcoin.coinbase', side_effect=OSError('offline'))
    @patch('bitcoin.kraken', return_value=Quote(100, 0, 'Kraken', 'UTC day'))
    def test_fallback(self, mock_kraken, mock_coinbase):
        self.assertEqual(get_quote().source, 'Kraken')

    @patch('bitcoin.coinbase', side_effect=OSError('offline'))
    @patch('bitcoin.kraken', side_effect=ValueError('bad data'))
    def test_both_fail(self, mock_kraken, mock_coinbase):
        with self.assertRaises(RuntimeError):
            get_quote()

    def test_settings_location(self):
        self.assertEqual(
            bitcoin.CONFIG,
            Path(bitcoin.__file__).resolve().parent / 'settings.json',
        )


if __name__ == '__main__':
    unittest.main(verbosity=2)
