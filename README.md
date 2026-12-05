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
- Click the close icon or select **Exit** to close the widget.

## Features

- BTC/USD price from Coinbase, with Kraken as a fallback.
- Automatic updates 30 seconds after each completed request.
- Price change in green or red: rolling 24 hours on Coinbase, or since midnight UTC on Kraken.
- Last successful update time and data source.
- Stale-price warning when both APIs are unavailable.
- Background network requests keep the interface responsive.

## Settings

The widget creates `settings.json` in the same folder as `bitcoin.pyw` when closed normally. It saves the window position and always-on-top preference. No settings are written to the user's home directory or registry. Delete `settings.json` while the widget is closed to reset its preferences. The folder must be writable to save settings. This file is excluded from Git.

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
