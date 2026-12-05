"""Desktop BTC/USD price widget."""
import json
import logging
import math
import tkinter as tk
from tkinter import messagebox
from dataclasses import dataclass
from datetime import datetime
from http.client import HTTPException
from pathlib import Path
from queue import Empty, Queue
from threading import Thread
from urllib.request import Request, urlopen

COINBASE = 'https://api.exchange.coinbase.com/products/BTC-USD/stats'
KRAKEN = 'https://api.kraken.com/0/public/Ticker?pair=XBTUSD'


@dataclass(frozen=True)
class Quote:
    price: float
    change: float
    source: str
    period: str


def fetch_json(url: str) -> dict:
    request = Request(url, headers={
        'User-Agent': 'BitcoinDesktopWidget/1.0',
        'Accept': 'application/json',
    })
    with urlopen(request, timeout=8) as response:
        payload = response.read(65537)
    if len(payload) > 65536:
        raise ValueError('Response too large')
    data = json.loads(payload)
    if not isinstance(data, dict):
        raise ValueError('Invalid response')
    return data


def make_quote(last: object, opening: object, source: str,
               period: str) -> Quote:
    if not isinstance(last, (str, int, float)) or isinstance(last, bool):
        raise ValueError('Invalid price')
    if not isinstance(opening, (str, int, float)) or isinstance(opening, bool):
        raise ValueError('Invalid opening price')
    price, base = float(last), float(opening)
    if not all(math.isfinite(v) and v > 0 for v in (price, base)):
        raise ValueError('Invalid price')
    change = (price / base - 1) * 100
    if not math.isfinite(change):
        raise ValueError('Invalid change')
    return Quote(price, change, source, period)


def coinbase() -> Quote:
    data = fetch_json(COINBASE)
    return make_quote(data['last'], data['open'], 'Coinbase', '24h')


def kraken() -> Quote:
    data = fetch_json(KRAKEN)
    if data['error']:
        raise ValueError('Kraken API error')
    ticker = next(iter(data['result'].values()))
    return make_quote(ticker['c'][0], ticker['o'], 'Kraken', 'UTC day')


def get_quote() -> Quote:
    errors = []
    for name, provider in (('Coinbase', coinbase), ('Kraken', kraken)):
        try:
            return provider()
        except (OSError, ValueError, TypeError, KeyError, IndexError,
                StopIteration, AttributeError, OverflowError, HTTPException) as error:
            logging.warning('%s: %s', name, error)
            errors.append(f'{name}: {error}')
    raise RuntimeError(' | '.join(errors))


BG = '#141820'
MUTED = '#a0a6b0'
RED = '#f87171'
GREEN = '#4ade80'
CONFIG = Path(__file__).resolve().parent / 'settings.json'
INTERVAL = 30_000


class BitcoinWidget(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title('Bitcoin Desktop Widget')
        self.configure(bg=BG)
        self.overrideredirect(True)
        self.geometry('310x165+100+100')
        self.attributes('-topmost', True)
        self.results: Queue[Quote | str] = Queue()
        self.last_update = ''
        self.error = ''
        self.offset = (0, 0)
        self.restore()

        header = tk.Frame(self, bg=BG)
        header.pack(fill='x', padx=15, pady=(10, 0))
        self.label(header, '₿ BTC / USD', 12, '#f7931a').pack(side='left')
        close = self.label(header, '✕', 12, MUTED)
        close.configure(cursor='hand2')
        close.pack(side='right')
        close.bind('<Button-1>', lambda _: self.close())
        self.price = self.label(self, 'Loading...', 30, '#ffffff')
        self.price.pack(pady=(3, 0))
        self.change = self.label(self, '', 12, MUTED)
        self.change.pack()
        self.status = self.label(self, 'Connecting...', 9, MUTED)
        self.status.pack(pady=7)
        self.menu = tk.Menu(self, tearoff=False)
        self.topmost = tk.BooleanVar(value=bool(self.attributes('-topmost')))
        self.menu.add_checkbutton(label='Always on top', variable=self.topmost,
                                  command=self.toggle_topmost)
        self.menu.add_command(label='Connection details', command=self.details)
        self.menu.add_separator()
        self.menu.add_command(label='Exit', command=self.close)
        self.bind_all('<ButtonPress-1>', self.start_move)
        self.bind_all('<B1-Motion>', self.move)
        self.bind_all('<Button-3>', self.show_menu)
        self.bind('<Escape>', lambda _: self.close())
        self.protocol('WM_DELETE_WINDOW', self.close)
        self.refresh()
        self.after(100, self.poll)

    @staticmethod
    def label(parent: tk.Misc, text: str, size: int, color: str) -> tk.Label:
        return tk.Label(parent, text=text, font=('Segoe UI', size),
                        fg=color, bg=BG)

    def restore(self) -> None:
        try:
            data = json.loads(CONFIG.read_text(encoding='utf-8'))
            x, y = int(data['x']), int(data['y'])
            if (0 <= x <= max(0, self.winfo_screenwidth() - 310)
                    and 0 <= y <= max(0, self.winfo_screenheight() - 165)):
                self.geometry(f'+{x}+{y}')
            self.attributes('-topmost', data.get('topmost') is not False)
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError, KeyError, AttributeError,
                OverflowError) as error:
            logging.warning('Cannot load settings: %s', error)

    def close(self) -> None:
        try:
            CONFIG.write_text(json.dumps({'x': self.winfo_x(),
                'y': self.winfo_y(), 'topmost': self.topmost.get()}), encoding='utf-8')
        except OSError as error:
            logging.warning('Settings: %s', error)
        self.destroy()

    def start_move(self, event: tk.Event) -> None:
        self.offset = (event.x_root - self.winfo_x(), event.y_root - self.winfo_y())

    def move(self, event: tk.Event) -> None:
        x = event.x_root - self.offset[0]
        y = event.y_root - self.offset[1]
        x = min(max(0, x), max(0, self.winfo_screenwidth() - 310))
        y = min(max(0, y), max(0, self.winfo_screenheight() - 165))
        self.geometry(f'+{x}+{y}')

    def toggle_topmost(self) -> None:
        self.attributes('-topmost', self.topmost.get())

    def show_menu(self, event: tk.Event) -> None:
        try:
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()

    def details(self) -> None:
        messagebox.showinfo('Connection details', self.error or 'No connection errors.', parent=self)

    def worker(self) -> None:
        try:
            self.results.put(get_quote())
        except RuntimeError as error:
            self.results.put(str(error))

    def refresh(self) -> None:
        Thread(target=self.worker, daemon=True).start()

    def poll(self) -> None:
        try:
            result = self.results.get_nowait()
        except Empty:
            self.after(100, self.poll)
            return
        if isinstance(result, str):
            self.error = result
            self.status.config(text=f'Stale · {self.last_update}' if self.last_update else 'Connection error · right-click', fg=RED)
        else:
            self.error = ''
            self.last_update = datetime.now().strftime('%H:%M:%S')
            self.price.config(text=f'${result.price:,.2f}')
            self.change.config(text=f'{result.change:+.2f}% / {result.period}',
                               fg=GREEN if result.change >= 0 else RED)
            self.status.config(text=f'{result.source} · {self.last_update}', fg=MUTED)
        self.after(INTERVAL, self.refresh)
        self.after(100, self.poll)


if __name__ == '__main__':
    logging.basicConfig(level=logging.WARNING)
    BitcoinWidget().mainloop()
