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


class HistoryTests(unittest.TestCase):
    def test_normalize(self):
        rows = [[20, 0, 0, 0, '110'], [10, 0, 0, 0, '100'],
                [20, 0, 0, 0, '120'], [1, 0, 0, 0, '90']]
        self.assertEqual(bitcoin.normalize_points(rows, 4, 5, 30),
                         [(10, 100), (20, 120)])

    @patch('bitcoin.time', return_value=2_000_000_000)
    @patch('bitcoin.fetch_json')
    def test_year_pagination(self, fetch, clock):
        fetch.return_value = [[1_999_900_000, 0, 0, 0, '100']]
        points, source = bitcoin.get_history('1Y', 'Coinbase')
        self.assertEqual(source, 'Coinbase')
        self.assertEqual(fetch.call_count, 2)
        self.assertEqual(len(points), 1)

    @patch('bitcoin.time', return_value=2_000_000_000)
    @patch('bitcoin.fetch_json')
    def test_history_fallback(self, fetch, clock):
        fetch.side_effect = [OSError('offline'), {
            'error': [], 'result': {'last': 123, 'XXBTZUSD': [
                [1_999_999_900, '100', '100', '100', '100']]}}]
        points, source = bitcoin.get_history('1h', 'Coinbase')
        self.assertEqual(source, 'Kraken')
        self.assertEqual(points[0][1], 100)

    def test_minute_no_api(self):
        with patch('bitcoin.fetch_json') as fetch:
            with self.assertRaises(ValueError):
                bitcoin.get_history('1m', 'Coinbase')
            fetch.assert_not_called()

    def test_rate_limit(self):
        from urllib.error import HTTPError
        from email.message import Message
        headers = Message()
        headers['Retry-After'] = '90'
        host = 'api.exchange.coinbase.com'
        with patch.dict(bitcoin.COOLDOWN, clear=True), \
                patch.dict(bitcoin.LAST_REQUEST, clear=True), \
                patch.dict(bitcoin.FAILURES, clear=True), \
                patch('bitcoin.monotonic', return_value=100), \
                patch('bitcoin.sleep'), \
                patch('bitcoin.urlopen', side_effect=HTTPError(
                    bitcoin.COINBASE, 429, 'Limited', headers, None)) as request:
            with self.assertRaises(HTTPError):
                bitcoin.fetch_json(bitcoin.COINBASE)
            self.assertEqual(bitcoin.COOLDOWN[host], 190)
            with self.assertRaises(OSError):
                bitcoin.fetch_json(bitcoin.COINBASE)
            self.assertEqual(request.call_count, 1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
