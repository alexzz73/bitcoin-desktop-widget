# Bitcoin Desktop Widget

A lightweight BTC/USD desktop price widget for Windows, written in Python and Tkinter. No API keys or third-party Python packages required.

## Features

- Latest BTC/USD quote, refreshed 30 seconds after each completed request.
- Coinbase with Kraken fallback; percentage periods are labeled separately (24h or UTC trading day).
- Draggable borderless window, optional always-on-top mode, saved position.
- Stale-price warning and connection diagnostics via the context menu.
- Network requests run outside the GUI thread.

## Run

Install Python 3.10+ with Tcl/Tk from https://www.python.org/downloads/. Double-click `bitcoin.pyw`, or run `pythonw bitcoin.pyw` on Windows. Right-click for settings; use the close icon to exit. Settings are stored in `.bitcoin-desktop-widget.json` in your home directory. Position restoration is limited to the primary display.

## Tests

```sh
python -m unittest discover -s tests -v
```

Tests use mocked API responses. Live network and Windows GUI behavior require local verification.

## Data and privacy

Requests go directly to public Coinbase Exchange and Kraken endpoints. No account credentials, trading, or telemetry. Quotes may be delayed or unavailable. Review each provider's current market-data terms before redistribution or commercial use. The source-code license does not grant rights to third-party market data.

## License

MIT (see LICENSE). Provided as-is, without warranty.
