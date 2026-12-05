"""Desktop BTC/USD price widget."""
import json
import logging
import math
import tkinter as tk
from tkinter import messagebox
from dataclasses import dataclass
from datetime import datetime, timezone
from collections import deque
from email.utils import parsedate_to_datetime
from time import monotonic, sleep, time
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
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


LAST_REQUEST: dict[str, float] = {}
COOLDOWN: dict[str, float] = {}
FAILURES: dict[str, int] = {}


def fetch_json(url: str) -> dict | list:
    """Limit requests per host and respect rate-limit responses."""
    host = urlsplit(url).netloc
    if monotonic() < COOLDOWN.get(host, 0):
        raise OSError('API cooling down')
    sleep(max(0, LAST_REQUEST.get(host, 0) + 2 - monotonic()))
    LAST_REQUEST[host] = monotonic()
    request = Request(url, headers={
        'User-Agent': 'BitcoinDesktopWidget/1.1',
        'Accept': 'application/json',
    })
    try:
        with urlopen(request, timeout=8) as response:
            payload = response.read(262145)
    except HTTPError as error:
        if error.code == 429 or error.code >= 500:
            count = FAILURES.get(host, 0) + 1
            FAILURES[host] = count
            delay = min(300, 30 * 2 ** min(count - 1, 4))
            retry = error.headers.get('Retry-After', '') if error.headers else ''
            try:
                delay = max(delay, int(retry))
            except ValueError:
                try:
                    delay = max(delay, parsedate_to_datetime(retry).timestamp() - time())
                except (ValueError, TypeError, OverflowError):
                    pass
            COOLDOWN[host] = monotonic() + delay
        raise
    FAILURES.pop(host, None)
    if len(payload) > 262144:
        raise ValueError('Response too large')
    data = json.loads(payload)
    if not isinstance(data, (dict, list)):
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


# Range, Coinbase candle seconds, Kraken candle minutes, refresh seconds.
PERIODS = {
    '1m': (60, 0, 0, 5),
    '1h': (3600, 60, 1, 120),
    '1D': (86400, 300, 5, 300),
    '1W': (604800, 3600, 60, 900),
    '1M': (2592000, 21600, 240, 3600),
    '1Y': (31536000, 86400, 1440, 14400),
}

Point = tuple[float, float]
ERRORS = (OSError, ValueError, TypeError, KeyError, IndexError,
          StopIteration, AttributeError, OverflowError, HTTPException)


def normalize_points(rows: list, close_index: int, start: float,
                     end: float, candle_seconds: int = 0) -> list[Point]:
    """Validate, deduplicate and sort market history."""
    points = {}
    for row in rows:
        stamp = float(row[0])
        price = make_quote(row[close_index], row[close_index], '', '').price
        if math.isfinite(stamp) and stamp <= end:
            stamp = min(stamp + candle_seconds, end)
            if start <= stamp:
                points[stamp] = price
    if not points:
        raise ValueError('No historical data')
    return sorted(points.items())


def get_history(period: str, preferred: str) -> tuple[list[Point], str]:
    duration, granularity, minutes, _ = PERIODS[period]
    if not granularity:
        raise ValueError('Minute chart uses local samples')
    end = int(time())
    start = end - duration
    errors = []
    sources = ('Kraken', 'Coinbase') if preferred == 'Kraken' else ('Coinbase', 'Kraken')
    for source in sources:
        try:
            if source == 'Coinbase':
                rows = []
                cursor = start // granularity * granularity
                while cursor < end:
                    stop = min(end, cursor + 299 * granularity)
                    params = urlencode({
                        'granularity': granularity,
                        'start': datetime.fromtimestamp(cursor, timezone.utc).isoformat(),
                        'end': datetime.fromtimestamp(stop, timezone.utc).isoformat(),
                    })
                    batch = fetch_json('https://api.exchange.coinbase.com/products/BTC-USD/candles?' + params)
                    if not isinstance(batch, list):
                        raise ValueError('Invalid Coinbase history')
                    rows.extend(batch)
                    cursor = stop
                return normalize_points(rows, 4, start, end, granularity), source
            params = urlencode({'pair': 'XBTUSD', 'interval': minutes, 'since': start})
            data = fetch_json('https://api.kraken.com/0/public/OHLC?' + params)
            if data['error']:
                raise ValueError(str(data['error']))
            rows = next(value for key, value in data['result'].items() if key != 'last')
            return normalize_points(rows, 4, start, end, minutes * 60), source
        except ERRORS as error:
            errors.append(f'{source}: {error}')
    raise RuntimeError(' | '.join(errors))


BG = '#141820'
MUTED = '#a0a6b0'
RED = '#f87171'
GREEN = '#4ade80'
CONFIG = Path(__file__).resolve().parent / 'settings.json'
WIDTH = 270


class BitcoinWidget(tk.Tk):
    """Compact price display with an optional history chart."""

    def __init__(self) -> None:
        super().__init__()
        self.title('Bitcoin Desktop Widget')
        self.configure(bg=BG)
        self.overrideredirect(True)
        self.attributes('-topmost', True)
        self.geometry('+100+100')
        self.shown = False
        self.period = '1D'
        self.offset = (0, 0)
        self.results: Queue = Queue()
        self.busy = False
        self.next_quote = 0.0
        self.quote_failures = 0
        self.history_due: dict[str, float] = {}
        self.history_failures: dict[str, int] = {}
        self.cache: dict[str, tuple[list[Point], str]] = {}
        self.samples: deque[tuple[float, float, str]] = deque(maxlen=100)
        self.latest: Quote | None = None
        self.last_update = ''
        self.quote_error = ''
        self.history_errors: dict[str, str] = {}
        self.restore()
        header = tk.Frame(self, bg=BG)
        header.pack(fill='x', padx=9, pady=(5, 0))
        self.label(header, '₿ BTC / USD', 10, '#f7931a').pack(side='left')
        self.button(header, '×', self.close).pack(side='right')
        self.price = self.label(self, 'Loading...', 25, '#ffffff')
        self.price.pack()
        self.change = self.label(self, '', 10, MUTED)
        self.change.pack()
        self.chart = tk.Frame(self, bg=BG)
        tabs = tk.Frame(self.chart, bg=BG)
        tabs.pack(fill='x', padx=5)
        self.tabs = {}
        for period in PERIODS:
            button = self.button(tabs, period, lambda p=period: self.select(p))
            button.pack(side='left', expand=True, fill='x')
            self.tabs[period] = button
        self.canvas = tk.Canvas(self.chart, width=WIDTH-10, height=104,
                                bg=BG, highlightthickness=0)
        self.canvas.pack(padx=5)
        self.canvas.bind('<Motion>', self.hover)
        self.canvas.bind('<Leave>', lambda _: self.canvas.delete('hover'))
        self.plotted: list[tuple[float, float, float, float]] = []
        self.chart_status = self.label(self.chart, '', 8, MUTED)
        self.chart_status.pack()
        footer = tk.Frame(self, bg=BG)
        footer.pack(fill='x', padx=7, pady=(1, 4))
        self.footer = footer
        self.status = self.label(footer, 'Connecting...', 8, MUTED)
        self.status.pack(side='left')
        self.toggle = self.button(footer, 'Show chart', self.toggle_chart)
        self.toggle.pack(side='right')
        self.topmost = tk.BooleanVar(value=bool(self.attributes('-topmost')))
        self.menu = tk.Menu(self, tearoff=False)
        self.menu.add_checkbutton(label='Always on top', variable=self.topmost,
                                  command=lambda: self.attributes('-topmost', self.topmost.get()))
        self.menu.add_command(label='Show / hide chart', command=self.toggle_chart)
        self.menu.add_command(label='Connection details', command=self.details)
        self.menu.add_separator()
        self.menu.add_command(label='Exit', command=self.close)
        for widget in (self, header, header.winfo_children()[0], self.price, self.change, self.status):
            widget.bind('<ButtonPress-1>', self.start_move)
            widget.bind('<B1-Motion>', self.move)
        self.bind_all('<Button-3>', self.show_menu)
        self.bind('<Escape>', lambda _: self.close())
        self.protocol('WM_DELETE_WINDOW', self.close)
        self.layout_chart()
        self.after(100, self.tick)

    @staticmethod
    def label(parent: tk.Misc, text: str, size: int, color: str) -> tk.Label:
        return tk.Label(parent, text=text, font=('Segoe UI', size), fg=color, bg=BG)

    @staticmethod
    def button(parent: tk.Misc, text: str, command) -> tk.Button:
        return tk.Button(parent, text=text, command=command, font=('Segoe UI', 8),
                         bg=BG, fg='#93c5fd', activebackground='#343c49',
                         activeforeground='white', relief='flat', bd=0,
                         cursor='hand2', padx=3, pady=0)

    def restore(self) -> None:
        try:
            data = json.loads(CONFIG.read_text(encoding='utf-8'))
            x, y = int(data.get('x', 100)), int(data.get('y', 100))
            self.geometry(f'+{max(0, x)}+{max(0, y)}')
            self.attributes('-topmost', data.get('topmost') is not False)
            self.shown = data.get('show_chart') is True
            if data.get('period') in PERIODS:
                self.period = data['period']
        except FileNotFoundError:
            pass
        except ERRORS as error:
            logging.warning('Settings: %s', error)

    def close(self) -> None:
        try:
            CONFIG.write_text(json.dumps({'x': self.winfo_x(), 'y': self.winfo_y(),
                'topmost': self.topmost.get(), 'show_chart': self.shown,
                'period': self.period}, indent=2), encoding='utf-8')
        except OSError as error:
            logging.warning('Settings: %s', error)
        self.destroy()

    def place_window(self, x: int, y: int) -> None:
        x = min(max(0, x), max(0, self.winfo_screenwidth() - WIDTH))
        y = min(max(0, y), max(0, self.winfo_screenheight() - self.winfo_height()))
        self.geometry(f'+{x}+{y}')

    def start_move(self, event: tk.Event) -> None:
        self.offset = (event.x_root - self.winfo_x(), event.y_root - self.winfo_y())

    def move(self, event: tk.Event) -> None:
        self.place_window(event.x_root - self.offset[0], event.y_root - self.offset[1])

    def show_menu(self, event: tk.Event) -> None:
        try:
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()

    def details(self) -> None:
        messagebox.showinfo('Connection details', '\n'.join(filter(None, (
            self.quote_error, self.history_errors.get(self.period, '')))) or 'No connection errors.', parent=self)

    def layout_chart(self) -> None:
        if self.shown:
            self.chart.pack(before=self.footer, fill='x')
        else:
            self.chart.pack_forget()
        self.toggle.config(text='Hide chart' if self.shown else 'Show chart')
        self.update_idletasks()
        self.geometry(f'{WIDTH}x{self.winfo_reqheight()}')
        self.update_idletasks()
        self.place_window(self.winfo_x(), self.winfo_y())
        self.draw()

    def toggle_chart(self) -> None:
        self.shown = not self.shown
        if not self.quote_failures:
            self.next_quote = min(self.next_quote, monotonic() + self.quote_interval())
        self.layout_chart()

    def select(self, period: str) -> None:
        self.period = period
        if not self.quote_failures:
            self.next_quote = min(self.next_quote, monotonic() + self.quote_interval())
        self.draw()

    def quote_interval(self) -> int:
        return 5 if self.shown and self.period == '1m' else 30

    def worker(self, kind: str, period: str, source: str) -> None:
        try:
            value = get_quote() if kind == 'quote' else get_history(period, source)
        except (RuntimeError, *ERRORS) as error:
            value = str(error)
        self.results.put((kind, period, value))

    def tick(self) -> None:
        try:
            kind, period, result = self.results.get_nowait()
        except Empty:
            pass
        else:
            self.busy = False
            self.receive(kind, period, result)
        now = monotonic()
        if not self.busy:
            kind = None
            if now >= self.next_quote:
                kind = 'quote'
            elif self.shown and self.period != '1m' and now >= self.history_due.get(self.period, 0):
                kind = 'history'
            if kind:
                self.busy = True
                Thread(target=self.worker, args=(kind, self.period,
                       self.latest.source if self.latest else 'Coinbase'), daemon=True).start()
        self.after(150, self.tick)

    def receive(self, kind: str, period: str, result) -> None:
        now = monotonic()
        if kind == 'quote':
            if isinstance(result, str):
                self.quote_error = result
                self.quote_failures += 1
                self.status.config(text='Stale · ' + self.last_update if self.last_update else 'Connection error', fg=RED)
            else:
                self.quote_failures = 0
                self.quote_error = ''
                self.latest = result
                self.last_update = datetime.now().strftime('%H:%M:%S')
                self.samples.append((time(), result.price, result.source))
                self.price.config(text=f'${result.price:,.2f}')
                self.change.config(text=f'{result.change:+.2f}% / {result.period}', fg=GREEN if result.change >= 0 else RED)
                self.status.config(text=f'{result.source} · {self.last_update}', fg=MUTED)
            delay = min(300, 30 * 2 ** min(self.quote_failures - 1, 4)) if self.quote_failures else self.quote_interval()
            self.next_quote = now + delay
        else:
            if isinstance(result, str):
                self.history_errors[period] = result
                count = self.history_failures.get(period, 0) + 1
                self.history_failures[period] = count
                self.history_due[period] = now + min(300, 30 * 2 ** min(count - 1, 4))
            else:
                self.cache[period] = result
                self.history_errors.pop(period, None)
                self.history_failures.pop(period, None)
                self.history_due[period] = now + PERIODS[period][3]
        self.draw()

    def draw(self) -> None:
        if not self.shown:
            return
        for key, button in self.tabs.items():
            button.config(bg='#343c49' if key == self.period else BG)
        self.canvas.delete('all')
        self.plotted = []
        end = time()
        start = end - PERIODS[self.period][0]
        if self.period == '1m':
            source = self.latest.source if self.latest else ''
            points = [(t, p) for t, p, s in self.samples if t >= start and s == source]
        else:
            points, source = self.cache.get(self.period, ([], ''))
            points = [(t, p) for t, p in points if t >= start]
            if points and self.latest and self.latest.source == source and not self.quote_error:
                stamp, price, _ = self.samples[-1]
                if stamp > points[-1][0]:
                    points.append((stamp, price))
        status = source
        if self.period in self.history_errors:
            status = (source + ' · Stale history') if points else 'History unavailable'
        if len(points) < 2:
            self.chart_status.config(text=('Collecting samples...' if self.period == '1m' else status or 'Loading history...'))
            return
        low, high = min(p for _, p in points), max(p for _, p in points)
        margin = max((high-low)*0.05, high*0.00001)
        low, high = low-margin, high+margin
        width, height = WIDTH-10, 104
        right = width-55
        for i in range(4):
            y = 8+i*26
            self.canvas.create_line(4, y, right, y, fill='#303640', dash=(2, 3))
            self.canvas.create_text(right+4, y, anchor='w', fill=MUTED,
                font=('Segoe UI', 8), text=f'{high-i*(high-low)/3:,.0f}')
        coords = []
        for stamp, price in points:
            x = 4+(stamp-start)/(end-start)*(right-4)
            y = 8+(high-price)/(high-low)*78
            coords.extend((x, y))
            self.plotted.append((x, y, stamp, price))
        color = GREEN if points[-1][1] >= points[0][1] else RED
        self.canvas.create_line(*coords, fill=color, width=1.5)
        self.canvas.create_text(4, height-4, anchor='sw', fill=MUTED,
                                font=('Segoe UI', 7), text=self.period + ' ago')
        self.canvas.create_text(right, height-4, anchor='se', fill=MUTED,
                                font=('Segoe UI', 7), text='Now')
        self.chart_status.config(text=status + (' · partial samples' if self.period == '1m' and points[0][0] > start+10 else ''))

    def hover(self, event: tk.Event) -> None:
        self.canvas.delete('hover')
        if not self.plotted:
            return
        x, y, stamp, price = min(self.plotted, key=lambda p: abs(p[0]-event.x))
        self.canvas.create_line(x, 4, x, 89, fill=MUTED, dash=(2, 2), tags='hover')
        self.canvas.create_oval(x-3, y-3, x+3, y+3, fill='white', tags='hover')
        label = f'{datetime.fromtimestamp(stamp):%d %b %H:%M:%S}  ${price:,.2f}'
        self.canvas.create_rectangle(2, 0, WIDTH-12, 18, fill=BG, outline='', tags='hover')
        self.canvas.create_text(5, 9, text=label, anchor='w', fill='white', font=('Segoe UI', 8), tags='hover')


if __name__ == '__main__':
    logging.basicConfig(level=logging.WARNING)
    BitcoinWidget().mainloop()
