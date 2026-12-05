# Bitcoin Desktop Widget

A lightweight Windows desktop widget that displays the Bitcoin price in US dollars (BTC/USD). Written in Python using Tkinter, with no external dependencies or API keys.

## Quick start

1. Install [Python 3.10 or newer](https://www.python.org/downloads/windows/) with Tcl/Tk support. Select **Add Python to PATH** during installation if available.
2. [Download the project ZIP](https://github.com/alexzz73/bitcoin-desktop-widget/archive/refs/heads/main.zip) and extract it to a writable folder.
3. Double-click `bitcoin.pyw` to start the widget.

Alternatively, open PowerShell in the extracted folder and run:

```powershell
pythonw .\bitcoin.pyw
```

To start with a console for troubleshooting:

```powershell
python .\bitcoin.pyw
```

No `pip install` command is required. Only `bitcoin.pyw` is needed to run the widget.

## Controls

- Left-click and drag the widget to move it on the primary display.
- Right-click the widget to open its context menu.
- **Always on top** toggles whether the widget stays above other windows.
- **Connection details** displays the latest connection error, if any.
- Click **Show chart** or **Hide chart** to expand or collapse the graph. Select a period and hover over the plot to inspect a price and local time.
- Click the close icon or select **Exit** to close the widget.

## Features

- BTC/USD price from Coinbase, with Kraken as a fallback.
- Automatic updates every 30 seconds (5 seconds with the minute chart visible), after each completed request.
- Price change in green or red: rolling 24 hours on Coinbase, or since midnight UTC on Kraken.
- Last successful update time and data source.
- Stale-price warning when both APIs are unavailable.
- Background network requests keep the interface responsive.

## Chart

The chart is hidden by default. Quotes continue updating when it is hidden; no new history requests are started until it is opened again. An already-running request may finish. The last quote is appended to matching-source history without another API call. History is cached in memory for the current session.

| Range | History resolution | Refresh interval |
| --- | --- | --- |
| 1m | Local quote samples, 5 seconds while visible | No history request |
| 1h | 1 minute | 2 minutes |
| 1D | 5 minutes | 5 minutes |
| 1W | 1 hour | 15 minutes |
| 1M | 6 hours (Kraken: 4 hours) | 1 hour |
| 1Y | 1 day | 4 hours |

The minute chart fills gradually from actual samples; no fabricated historical ticks. Month and year represent rolling 30- and 365-day windows. Coinbase year history uses two requests. Candle closes are plotted at the end of their intervals (the current incomplete candle at request time). History may have gaps. The displayed source is labeled separately for the chart.

Requests are serialized, spaced at least two seconds apart per host, and backed off after failures. HTTP 429 and server errors trigger a provider cooldown, respecting Retry-After when supplied. This reduces load but does not guarantee unrestricted API access.

## Settings

The widget creates `settings.json` in the same folder as `bitcoin.pyw` when closed normally. It saves the window position, always-on-top preference, chart visibility and selected range. No settings are written to the user's home directory or registry. Delete `settings.json` while the widget is closed to reset its preferences. The folder must be writable to save settings. This file is excluded from Git.

## Start automatically with Windows (optional)

Press `Win + R`, enter `shell:startup`, and place a shortcut to `bitcoin.pyw` in the Startup folder.

## Tests

From the project folder, run:

```powershell
python -m unittest discover -s tests -v
```

Or run the test script directly:

```powershell
python .\tests\test_market.py
```

Tests use mocked API responses. Warning messages during simulated connection failures are expected. Tests do not verify live API connectivity or the Windows GUI.

## Data and privacy

The widget requests public market data directly from Coinbase Exchange and Kraken. It does not require account credentials or execute trades. Prices may be delayed or unavailable. Review the providers' market-data terms before redistribution or commercial use.

## License

[MIT](LICENSE). The source-code license does not grant rights to third-party market data.
