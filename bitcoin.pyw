"""Desktop BTC/USD price widget."""
import json
import logging
import math
import sys
import webbrowser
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

VERSION = '1.1.4'
AUTHOR = 'alexzz73'
AUTHOR_URL = 'https://github.com/alexzz73'
REPOSITORY = 'https://github.com/alexzz73/bitcoin-desktop-widget'
ICON_DATA = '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'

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
CONFIG = Path(sys.executable if getattr(sys, 'frozen', False) else __file__).resolve().parent / 'settings.json'
WIDTH = 270


def clamp_position(x: int, y: int, width: int, height: int,
                   bounds: tuple[int, int, int, int]) -> tuple[int, int]:
    """Keep the window within a monitor work area."""
    left, top, right, bottom = bounds
    return (min(max(left, x), max(left, right - width)),
            min(max(top, y), max(top, bottom - height)))


class WindowsDesktop:
    """Use signed Win32 screen coordinates rather than Tk geometry offsets."""

    def __init__(self, window: tk.Tk) -> None:
        import ctypes
        from ctypes import wintypes as w

        self.ctypes = ctypes
        self.w = w
        self.api = ctypes.WinDLL('user32', use_last_error=True)

        class MonitorInfo(ctypes.Structure):
            _fields_ = [('cbSize', w.DWORD), ('rcMonitor', w.RECT),
                        ('rcWork', w.RECT), ('dwFlags', w.DWORD)]

        self.info_type = MonitorInfo
        signatures = {
            'GetAncestor': ([w.HWND, w.UINT], w.HWND),
            'GetWindowRect': ([w.HWND, ctypes.POINTER(w.RECT)], w.BOOL),
            'GetCursorPos': ([ctypes.POINTER(w.POINT)], w.BOOL),
            'MonitorFromRect': ([ctypes.POINTER(w.RECT), w.DWORD], w.HANDLE),
            'GetMonitorInfoW': ([w.HANDLE, ctypes.POINTER(MonitorInfo)], w.BOOL),
            'SetWindowPos': ([w.HWND, w.HWND, ctypes.c_int, ctypes.c_int,
                              ctypes.c_int, ctypes.c_int, w.UINT], w.BOOL),
        }
        for name, (args, result) in signatures.items():
            function = getattr(self.api, name)
            function.argtypes = args
            function.restype = result
        window.update_idletasks()
        self.hwnd = self.api.GetAncestor(window.winfo_id(), 2) or window.winfo_id()

    def rect(self):
        rect = self.w.RECT()
        if not self.api.GetWindowRect(self.hwnd, self.ctypes.byref(rect)):
            raise self.ctypes.WinError(self.ctypes.get_last_error())
        return rect

    def position(self) -> tuple[int, int]:
        rect = self.rect()
        return rect.left, rect.top

    def cursor(self) -> tuple[int, int]:
        point = self.w.POINT()
        if not self.api.GetCursorPos(self.ctypes.byref(point)):
            raise self.ctypes.WinError(self.ctypes.get_last_error())
        return point.x, point.y

    def place(self, x: int, y: int, constrain: bool = True) -> None:
        rect = self.rect()
        width, height = rect.right - rect.left, rect.bottom - rect.top
        if constrain:
            target = self.w.RECT(x, y, x + width, y + height)
            monitor = self.api.MonitorFromRect(self.ctypes.byref(target), 2)
            info = self.info_type()
            info.cbSize = self.ctypes.sizeof(info)
            if not monitor or not self.api.GetMonitorInfoW(monitor, self.ctypes.byref(info)):
                raise self.ctypes.WinError(self.ctypes.get_last_error())
            work = info.rcWork
            x, y = clamp_position(x, y, width, height,
                                  (work.left, work.top, work.right, work.bottom))
        # Preserve size, z-order and focus while moving the window.
        if not self.api.SetWindowPos(self.hwnd, None, x, y, 0, 0, 0x0015):
            raise self.ctypes.WinError(self.ctypes.get_last_error())


class BitcoinWidget(tk.Tk):
    """Compact price display with an optional history chart."""

    def __init__(self) -> None:
        super().__init__()
        self.title('Bitcoin Desktop Widget')
        self.icon = tk.PhotoImage(data=ICON_DATA)
        self.iconphoto(True, self.icon)
        self.header_icon = self.icon.subsample(4, 4)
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
        self.desktop = None
        self.saved_position = (100, 100)
        self.restore()
        header = tk.Frame(self, bg=BG)
        header.pack(fill='x', padx=9, pady=(5, 0))
        brand = self.label(header, ' BTC / USD', 10, '#f7931a')
        brand.configure(image=self.header_icon, compound='left')
        brand.pack(side='left')
        self.button(header, '×', self.close).pack(side='right')
        self.menu_button = self.button(header, 'Menu', self.open_menu)
        self.menu_button.pack(side='right', padx=(0, 3))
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
        self.menu.add_command(label="Author's GitHub", command=lambda: webbrowser.open(AUTHOR_URL))
        self.menu.add_command(label='Project on GitHub', command=lambda: webbrowser.open(REPOSITORY))
        self.menu.add_command(label='About', command=self.about)
        self.menu.add_separator()
        self.menu.add_command(label='Exit', command=self.close)
        self.drag_widgets = (self, header, brand, self.price, self.change, self.status)
        for widget in self.drag_widgets:
            widget.bind('<ButtonPress-1>', self.start_move)
            widget.bind('<B1-Motion>', self.move)
            widget.bind('<ButtonRelease-1>', self.finish_move)
        self.bind_all('<Button-3>', self.show_menu)
        self.bind('<Escape>', lambda _: self.close())
        self.protocol('WM_DELETE_WINDOW', self.close)
        self.layout_chart()
        if sys.platform == 'win32':
            self.desktop = WindowsDesktop(self)
        self.place_window(*self.saved_position)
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
            self.saved_position = (x, y)
            self.attributes('-topmost', data.get('topmost') is not False)
            if data.get('period') in PERIODS:
                self.period = data['period']
        except FileNotFoundError:
            pass
        except ERRORS as error:
            logging.warning('Settings: %s', error)

    def close(self) -> None:
        try:
            x, y = self.position()
            CONFIG.write_text(json.dumps({'x': x, 'y': y,
                'topmost': self.topmost.get(),
                'period': self.period}, indent=2), encoding='utf-8')
        except OSError as error:
            logging.warning('Settings: %s', error)
        self.destroy()

    def position(self) -> tuple[int, int]:
        if self.desktop is not None:
            return self.desktop.position()
        return self.winfo_x(), self.winfo_y()

    def place_window(self, x: int, y: int, constrain: bool = True) -> None:
        if self.desktop is not None:
            self.desktop.place(x, y, constrain)
            return
        x, y = clamp_position(x, y, WIDTH, self.winfo_height(),
                              (0, 0, self.winfo_screenwidth(), self.winfo_screenheight()))
        self.geometry(f'+{x}+{y}')

    def pointer(self, event: tk.Event) -> tuple[int, int]:
        if self.desktop is not None:
            return self.desktop.cursor()
        return event.x_root, event.y_root

    def start_move(self, event: tk.Event) -> None:
        if event.widget not in self.drag_widgets:
            return
        x, y = self.pointer(event)
        left, top = self.position()
        self.offset = (x - left, y - top)

    def move(self, event: tk.Event) -> None:
        if event.widget not in self.drag_widgets:
            return
        x, y = self.pointer(event)
        self.place_window(x - self.offset[0], y - self.offset[1], False)

    def finish_move(self, event: tk.Event) -> None:
        if event.widget not in self.drag_widgets:
            return
        self.place_window(*self.position())

    def open_menu(self) -> None:
        """Open the context menu below the header button."""
        self.popup_menu(self.menu_button.winfo_rootx(),
                        self.menu_button.winfo_rooty() + self.menu_button.winfo_height())

    def show_menu(self, event: tk.Event) -> None:
        self.popup_menu(event.x_root, event.y_root)

    def popup_menu(self, x: int, y: int) -> None:
        try:
            self.menu.tk_popup(x, y)
        finally:
            self.menu.grab_release()

    def about(self) -> None:
        dialog = tk.Toplevel(self)
        dialog.title('About Bitcoin Desktop Widget')
        dialog.transient(self)
        dialog.resizable(False, False)
        dialog.configure(bg=BG)
        dialog.attributes('-topmost', bool(self.attributes('-topmost')))
        self.label(dialog, f'Bitcoin Desktop Widget {VERSION}', 13, '#ffffff').pack(padx=20, pady=(16, 8))
        self.label(dialog, f'Author: {AUTHOR}\nCopyright © 2026 {AUTHOR}\nMIT License', 10, MUTED).pack(padx=20, pady=6)
        for title, url in (("Author's GitHub", AUTHOR_URL), ('Project on GitHub', REPOSITORY)):
            link = self.label(dialog, title, 10, '#60a5fa')
            link.configure(cursor='hand2', font=('Segoe UI', 10, 'underline'), takefocus=True)
            link.pack(pady=4)
            link.bind('<Button-1>', lambda _, target=url: webbrowser.open(target))
            link.bind('<Return>', lambda _, target=url: webbrowser.open(target))
        self.button(dialog, 'Close', dialog.destroy).pack(pady=(8, 16))
        dialog.bind('<Escape>', lambda _: dialog.destroy())
        dialog.grab_set()
        dialog.focus_set()

    def details(self) -> None:
        messagebox.showinfo('Connection details', '\n'.join(filter(None, (
            self.quote_error, self.history_errors.get(self.period, '')))) or 'No connection errors.', parent=self)

    def layout_chart(self) -> None:
        position = self.position()
        if self.shown:
            self.chart.pack(before=self.footer, fill='x')
        else:
            self.chart.pack_forget()
        self.toggle.config(text='Hide chart' if self.shown else 'Show chart')
        self.update_idletasks()
        self.geometry(f'{WIDTH}x{self.winfo_reqheight()}')
        self.update_idletasks()
        self.place_window(*position)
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
        except (RuntimeError,) + ERRORS as error:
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
