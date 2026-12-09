# PrimeMind AI V10.0
# Android-friendly Kivy scientific prime-number research app.
# Core Python only; Kivy is required for the graphical interface.

import math
import csv
import json
import os
from datetime import datetime
from collections import Counter

from kivy.app import App
from kivy.metrics import dp
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.tabbedpanel import TabbedPanel, TabbedPanelItem
from kivy.graphics import Color, RoundedRectangle
from kivy.utils import get_color_from_hex

# ---------- Theme ----------
BG = "#0B1220"
PANEL = "#142238"
PANEL2 = "#1B2D46"
BLUE = "#4DA3FF"
CYAN = "#67D5E8"
WHITE = "#EDF4FF"
MUTED = "#9AAFC9"
GREEN = "#5BD6A2"
ORANGE = "#FFCA70"
RED = "#FF7777"

Window.clearcolor = get_color_from_hex(BG)


def prime_sieve(limit):
    if limit < 2:
        return []
    sieve = bytearray(b"\x01") * (limit + 1)
    sieve[0:2] = b"\x00\x00"
    for p in range(2, math.isqrt(limit) + 1):
        if sieve[p]:
            start = p * p
            sieve[start:limit + 1:p] = b"\x00" * (((limit - start) // p) + 1)
    return [i for i, flag in enumerate(sieve) if flag]


def is_prime(n):
    if n < 2:
        return False
    if n in (2, 3):
        return True
    if n % 2 == 0 or n % 3 == 0:
        return n == 2 or n == 3
    k = 5
    while k * k <= n:
        if n % k == 0 or n % (k + 2) == 0:
            return False
        k += 6
    return True


def factorize(n):
    if n < 2:
        return []
    factors = []
    d = 2
    while d * d <= n:
        while n % d == 0:
            factors.append(d)
            n //= d
        d = 3 if d == 2 else d + 2
    if n > 1:
        factors.append(n)
    return factors


def make_ulam(limit):
    """Return coordinate/value/prime tuples for a square spiral."""
    side = math.ceil(math.sqrt(limit))
    if side % 2 == 0:
        side += 1
    x = y = 0
    dx, dy = 0, -1
    coords = []
    for value in range(1, side * side + 1):
        if value <= limit:
            coords.append((x, y, value, is_prime(value)))
        if x == y or (x < 0 and x == -y) or (x > 0 and x == 1 - y):
            dx, dy = -dy, dx
        x += dx
        y += dy
    return coords


class Card(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.padding = dp(12)
        self.spacing = dp(8)
        with self.canvas.before:
            Color(*get_color_from_hex(PANEL))
            self.bg_rect = RoundedRectangle(radius=[dp(14)])
        self.bind(pos=self._update, size=self._update)

    def _update(self, *_):
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size


class PrimeMindApp(App):
    title = "PrimeMind AI V10.0"

    def build(self):
        self.last_primes = []
        self.last_report = ""
        self.history = []
        root = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))

        header = Card(size_hint_y=None, height=dp(100))
        title = Label(text="[b]PRIMEMIND AI[/b]  [color=4DA3FF]V10.0[/color]",
                      markup=True, color=get_color_from_hex(WHITE),
                      font_size="23sp", size_hint_y=None, height=dp(38))
        subtitle = Label(text="MATHEMATICAL RESEARCH LABORATORY",
                         color=get_color_from_hex(MUTED), font_size="11sp")
        header.add_widget(title)
        header.add_widget(subtitle)
        root.add_widget(header)

        self.tabs = TabbedPanel(do_default_tab=False, tab_width=dp(112))
        self.tabs.background_color = get_color_from_hex(BG)
        self.tabs.strip_border = [0, 0, 0, 0]

        self.tabs.add_widget(self._build_dashboard_tab())
        self.tabs.add_widget(self._build_engine_tab())
        self.tabs.add_widget(self._build_pattern_tab())
        self.tabs.add_widget(self._build_ulam_tab())
        self.tabs.add_widget(self._build_report_tab())
        root.add_widget(self.tabs)

        footer = Label(text="Research tool • Patterns are observations, not mathematical proofs",
                       color=get_color_from_hex(MUTED), font_size="10sp",
                       size_hint_y=None, height=dp(22))
        root.add_widget(footer)
        self.tabs.default_tab = self.tabs.tab_list[-1] if self.tabs.tab_list else None
        # Open dashboard (first tab)
        if self.tabs.tab_list:
            self.tabs.switch_to(self.tabs.tab_list[-1])
        return root

    def make_tab(self, name, content):
        tab = TabbedPanelItem(text=name)
        tab.add_widget(content)
        return tab

    def label(self, text, size=14, color=WHITE, height=None, markup=False):
        lbl = Label(
            text=text, markup=markup, font_size=f"{size}sp",
            color=get_color_from_hex(color), size_hint_x=1,
            size_hint_y=None, height=dp(height or 34),
            halign="left", valign="middle"
        )
        # Important: calculate wrapping from the label's ACTUAL width.
        # Using the full screen width made labels inside half-width cards overflow.
        lbl.bind(width=lambda instance, width: setattr(
            instance, "text_size", (max(1, width), None)
        ))
        return lbl

    def button(self, text, callback, color=BLUE):
        b = Button(text=text, size_hint_y=None, height=dp(46),
                   background_normal="", background_down="",
                   background_color=get_color_from_hex(color),
                   color=get_color_from_hex("#07111F"),
                   font_size="14sp", bold=True)
        b.bind(on_release=callback)
        return b

    def input_box(self, hint, default=""):
        return TextInput(text=str(default), hint_text=hint, multiline=False,
                         size_hint_y=None, height=dp(46), font_size="16sp",
                         padding=[dp(10), dp(10)], foreground_color=get_color_from_hex(WHITE),
                         hint_text_color=get_color_from_hex(MUTED),
                         background_normal="", background_active="",
                         background_color=get_color_from_hex(PANEL2),
                         cursor_color=get_color_from_hex(CYAN))

    def output_box(self, height=280):
        # TextInput wraps long output and scrolls internally, avoiding overlap.
        return TextInput(
            text="Results will appear here.",
            multiline=True,
            readonly=True,
            size_hint_y=None,
            height=dp(height),
            font_size="13sp",
            padding=[dp(10), dp(10)],
            foreground_color=get_color_from_hex(WHITE),
            background_normal="",
            background_active="",
            background_color=get_color_from_hex("#0F1B2D"),
            cursor_color=get_color_from_hex(CYAN),
        )

    def scroll_content(self):
        scroll = ScrollView()
        box = BoxLayout(orientation="vertical", padding=dp(10),
                        spacing=dp(9), size_hint_y=None)
        box.bind(minimum_height=box.setter("height"))
        scroll.add_widget(box)
        return scroll, box

    def _build_dashboard_tab(self):
        scroll, box = self.scroll_content()
        box.add_widget(self.label("OVERVIEW", 18, CYAN, 40))
        box.add_widget(self.label(
            "Explore prime numbers, gaps, twin primes, factorization and visual patterns.",
            14, MUTED, 58))
        cards = GridLayout(
            cols=2, spacing=dp(8), size_hint_y=None,
            height=dp(236), row_default_height=dp(108),
            row_force_default=True
        )
        for heading, detail in [
            ("PRIME ENGINE", "Check and generate primes"),
            ("GAP ANALYSIS", "Study distances between primes"),
            ("ULAM SPIRAL", "Visualize prime locations"),
            ("RESEARCH", "Export TXT and CSV reports")
        ]:
            c = Card(size_hint_y=None, height=dp(108))
            c.add_widget(self.label(heading, 12, BLUE, 32))
            c.add_widget(self.label(detail, 10, MUTED, 48))
            cards.add_widget(c)
        box.add_widget(cards)
        box.add_widget(self.label("QUICK START", 16, CYAN, 36))
        box.add_widget(self.label("Open Prime Engine, enter an upper limit (e.g. 1000), then run an analysis.", 13, WHITE, 65))
        box.add_widget(self.label("Accuracy note: this program performs deterministic calculations for the tested range. It does not prove new prime conjectures or contain a trained AI model.", 12, ORANGE, 85))
        return self.make_tab("Home", scroll)

    def _build_engine_tab(self):
        scroll, box = self.scroll_content()
        box.add_widget(self.label("PRIME ENGINE", 18, CYAN, 40))
        self.n_input = self.input_box("Enter an integer or limit", "1000")
        box.add_widget(self.n_input)
        actions = GridLayout(cols=2, spacing=dp(7), size_hint_y=None, height=dp(98))
        actions.add_widget(self.button("Check Prime", self.check_prime))
        actions.add_widget(self.button("Factorize", self.do_factor))
        actions.add_widget(self.button("Generate Primes", self.generate))
        actions.add_widget(self.button("Full Analysis", self.full_analysis, GREEN))
        box.add_widget(actions)
        self.engine_output = self.output_box(300)
        box.add_widget(self.engine_output)
        return self.make_tab("Engine", scroll)

    def _build_pattern_tab(self):
        scroll, box = self.scroll_content()
        box.add_widget(self.label("PATTERN & GAP LAB", 18, CYAN, 40))
        self.pattern_input = self.input_box("Upper limit", "1000")
        box.add_widget(self.pattern_input)
        box.add_widget(self.button("Analyze prime gaps", self.analyze_gaps))
        self.pattern_output = self.output_box(340)
        box.add_widget(self.pattern_output)
        box.add_widget(self.label("Pattern suggestions describe observed frequencies only; they are not proofs of future primes.", 12, ORANGE, 65))
        return self.make_tab("Patterns", scroll)

    def _build_ulam_tab(self):
        scroll, box = self.scroll_content()
        box.add_widget(self.label("ULAM SPIRAL", 18, CYAN, 40))
        box.add_widget(self.label("A compact text visualization. • = composite / non-prime, * = prime", 12, MUTED, 55))
        self.ulam_input = self.input_box("Maximum value (up to 625 recommended)", "121")
        box.add_widget(self.ulam_input)
        box.add_widget(self.button("Generate spiral", self.show_ulam))
        self.ulam_output = self.label("Your spiral will appear here.", 12, GREEN, 360)
        self.ulam_output.valign = "top"
        box.add_widget(self.ulam_output)
        return self.make_tab("Ulam", scroll)

    def _build_report_tab(self):
        scroll, box = self.scroll_content()
        box.add_widget(self.label("RESEARCH & EXPORT", 18, CYAN, 40))
        box.add_widget(self.label("Run Full Analysis in Engine first. Then export the report as TXT or prime list as CSV.", 13, MUTED, 65))
        box.add_widget(self.button("Export TXT report", self.export_txt, GREEN))
        box.add_widget(self.button("Export prime list CSV", self.export_csv))
        self.export_output = self.label("Files will be saved in the app's accessible user_data_dir.", 12, WHITE, 65)
        box.add_widget(self.export_output)
        return self.make_tab("Reports", scroll)

    def get_n(self, field, minimum=0, maximum=2000000):
        try:
            n = int(field.text.strip())
            if not minimum <= n <= maximum:
                raise ValueError
            return n
        except Exception:
            self.popup("Invalid input", f"Enter a whole number from {minimum:,} to {maximum:,}.")
            return None

    def popup(self, title, message):
        content = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        content.add_widget(Label(text=message, color=get_color_from_hex(WHITE)))
        close = Button(text="Close", size_hint_y=None, height=dp(42))
        content.add_widget(close)
        pop = Popup(title=title, content=content, size_hint=(0.88, 0.42))
        close.bind(on_release=pop.dismiss)
        pop.open()

    def check_prime(self, *_):
        n = self.get_n(self.n_input, 0)
        if n is None:
            return
        result = is_prime(n)
        self.engine_output.text = f"{n:,} is {'PRIME' if result else 'NOT PRIME'}."

    def do_factor(self, *_):
        n = self.get_n(self.n_input, 1)
        if n is None:
            return
        factors = factorize(n)
        self.engine_output.text = f"Prime factorization of {n:,}:\n{factors if factors else 'No prime factors (n = 1)'}"

    def generate(self, *_):
        n = self.get_n(self.n_input, 2)
        if n is None:
            return
        primes = prime_sieve(n)
        self.last_primes = primes
        shown = ", ".join(map(str, primes[:250]))
        suffix = "\n... (showing first 250)" if len(primes) > 250 else ""
        self.engine_output.text = f"Primes up to {n:,}\nCount: {len(primes):,}\n\n{shown}{suffix}"

    def full_analysis(self, *_):
        n = self.get_n(self.n_input, 2)
        if n is None:
            return
        primes = prime_sieve(n)
        self.last_primes = primes
        gaps = [b-a for a, b in zip(primes, primes[1:])]
        twins = [(a, b) for a, b in zip(primes, primes[1:]) if b-a == 2]
        freq = Counter(gaps)
        avg_gap = sum(gaps)/len(gaps) if gaps else 0
        estimate = n / math.log(n) if n > 1 else 0
        report = [
            "PRIMEMIND AI V10.0 — RESEARCH REPORT",
            f"Generated: {datetime.now().isoformat(timespec='seconds')}",
            f"Search limit: {n:,}",
            f"Prime count: {len(primes):,}",
            f"First 30 primes: {primes[:30]}",
            f"Twin-prime pairs found: {len(twins):,}",
            f"First 30 twin pairs: {twins[:30]}",
            f"Average consecutive-prime gap: {avg_gap:.4f}",
            f"Largest observed gap: {max(gaps) if gaps else 0}",
            f"Prime density in [2, n]: {len(primes)/max(1,n-1):.6%}",
            f"Prime number theorem estimate n/ln(n): {estimate:.3f}",
            f"Gap frequencies: {dict(sorted(freq.items()))}",
            "",
            "CAUTION: Numerical observations are not proofs of conjectures."
        ]
        self.last_report = "\n".join(report)
        self.engine_output.text = self.last_report
        self.history.append({"limit": n, "count": len(primes), "time": datetime.now().isoformat()})

    def analyze_gaps(self, *_):
        n = self.get_n(self.pattern_input, 3)
        if n is None:
            return
        primes = prime_sieve(n)
        gaps = [b-a for a, b in zip(primes, primes[1:])]
        freq = Counter(gaps)
        twins = sum(1 for g in gaps if g == 2)
        lines = [
            f"Upper limit: {n:,}",
            f"Primes found: {len(primes):,}",
            f"Twin-prime pairs: {twins:,}",
            f"Mean gap: {sum(gaps)/len(gaps):.3f}" if gaps else "Mean gap: N/A",
            f"Maximum observed gap: {max(gaps) if gaps else 0}",
            "",
            "GAP | FREQUENCY",
            "----------------"
        ]
        lines += [f"{gap:>3} | {count}" for gap, count in sorted(freq.items())]
        self.pattern_output.text = "\n".join(lines)

    def show_ulam(self, *_):
        n = self.get_n(self.ulam_input, 2, 625)
        if n is None:
            return
        coords = make_ulam(n)
        min_x = min(p[0] for p in coords)
        max_x = max(p[0] for p in coords)
        min_y = min(p[1] for p in coords)
        max_y = max(p[1] for p in coords)
        grid = [[" " for _ in range(max_x-min_x+1)] for _ in range(max_y-min_y+1)]
        for x, y, value, prime in coords:
            grid[max_y-y][x-min_x] = "*" if prime else "."
        self.ulam_output.text = "\n".join(" ".join(row) for row in grid)

    def export_txt(self, *_):
        if not self.last_report:
            self.popup("No report yet", "Run Full Analysis in the Engine tab first.")
            return
        path = os.path.join(self.user_data_dir, "PrimeMind_Research_Report.txt")
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.last_report)
            self.export_output.text = f"Saved TXT report:\n{path}"
            self.popup("Export complete", f"Report saved:\n{path}")
        except Exception as e:
            self.popup("Export failed", str(e))

    def export_csv(self, *_):
        if not self.last_primes:
            self.popup("No prime list", "Generate primes or run Full Analysis first.")
            return
        path = os.path.join(self.user_data_dir, "PrimeMind_Prime_List.csv")
        try:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["index", "prime"])
                writer.writerows(enumerate(self.last_primes, start=1))
            self.export_output.text = f"Saved CSV file:\n{path}"
            self.popup("Export complete", f"CSV saved:\n{path}")
        except Exception as e:
            self.popup("Export failed", str(e))


if __name__ == "__main__":
    PrimeMindApp().run()
      
