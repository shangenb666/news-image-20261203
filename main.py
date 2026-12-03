"""Publish the news-image-20261203 entry: one picture summing up the
world news of Thursday 3 December 2026 ($100 in USDC).

The artwork is a 1024x1024 broadsheet front page drawn in code by
this program: a masthead naming the day, a numbered world map, 48
dated wire dispatches in two columns (each with a headline, one line
of detail, a WHY IT MATTERS line and a four-level status chip), a
UTC timeline, a numbers board and a DATE CHECK box that declares
what was left out and why. It is written to the output directory as
entry.png, a true-colour PNG inside the gate's 1 MiB and 1024x1024
limits.

The grader runs Python 3.13 with the standard library only and no
network, so this program uses no third-party package: the drawing,
the 5x7 bitmap font and the PNG encoder (zlib + struct) are all
written here. Nothing is read from the network, the clock or any
random source, so two runs produce identical bytes, which is what
the grader requires.

Every story was checked against reporting from 3 December 2026
before the page was drawn (sources are named on the page and listed
in README.md). The four leads:

* KIM IN BEIJING -- Kim Jong Un arrives in Beijing for his first
  state visit to China in 15 years; Xi Jinping vows "firm support"
  and pledges stronger economic and diplomatic ties.
* RUSSIAN STRIKES KILL 25 IN UKRAINE -- Russian strikes kill 25
  people across Ukraine, nine in Kyiv and six at a bus terminal in
  Kharkiv; shrapnel damages the German embassy in Kyiv, and the US
  warns the war risks spreading to NATO countries.
* MIGRANT BOAT: 100+ DEAD OFF MAURITANIA -- a boat carrying about
  300 people from Bargny, Senegal, bound for Spain capsizes off
  Nouadhibou, Mauritania; more than 100 are confirmed dead and the
  toll may reach 224. The boat sailed on 1 December; the 100+ toll
  was confirmed on 3 December, which is the date the page prints.
* BUFFETT DIES AT 96 -- Warren Buffett, Berkshire Hathaway's
  chairman emeritus and the "Oracle of Omaha", dies at 96; he built
  a $20 million textile firm into a $1.2 trillion company, and Greg
  Abel succeeded him as chief executive on 1 January 2026. Buffett
  died on 1 December; his obituaries and the market reckoning led
  the day's coverage, so the story is printed with its true date.

Status chips follow the key printed in the footer: OFFICIAL is an
authority's own word or count, CONFIRMED is two or more outlets,
REPORTED is one outlet or monitor, CLAIM is one side's word,
unverified. No figure is printed that the day's reporting did not
carry; where a claim is unproven the chip says so.

Run it by hand with:
    mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py

With no MAKEFUN_OUTPUT_DIR set it writes to /output, the directory
the grader provides. The output directory itself is never touched;
only the file the program creates is set to mode 0644, so the grader
can read it.
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024
SIZE_LIMIT = 1048576  # the gate accepts at most 1 MiB
PAPER = (247, 243, 234)
INK = (24, 28, 38)
NAVY = (18, 38, 76)
RED = (178, 34, 34)
GOLD = (201, 162, 39)
GREY = (60, 60, 60)
HAIR = (206, 199, 183)
SEA = (219, 228, 236)
LAND = (188, 204, 178)
CHIP = {
    "OFFICIAL": (18, 38, 76),
    "CONFIRMED": (16, 102, 60),
    "REPORTED": (146, 106, 8),
    "CLAIM": (178, 34, 34),
}

# A 5x7 bitmap font, one row per string, "#" on and "." off. The page
# is set in capitals throughout, so the font covers A-Z, 0-9 and the
# punctuation the copy uses. Glyphs are drawn at integer scales.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10101", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "10010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
}


class Canvas:
    """A plain RGB pixel buffer with flat-shape drawing helpers."""

    def __init__(self, width, height, colour):
        self.width = width
        self.height = height
        self.pixels = bytearray(colour) * (width * height)

    def set(self, x, y, colour):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            self.pixels[i:i + 3] = bytes(colour)

    def fill_rect(self, x, y, w, h, colour):
        x0, y0 = max(x, 0), max(y, 0)
        x1, y1 = min(x + w, self.width), min(y + h, self.height)
        for yy in range(y0, y1):
            base = (yy * self.width + x0) * 3
            self.pixels[base:base + (x1 - x0) * 3] = bytes(colour) * (x1 - x0)

    def rect(self, x, y, w, h, colour, thickness=1):
        self.fill_rect(x, y, w, thickness, colour)
        self.fill_rect(x, y + h - thickness, w, thickness, colour)
        self.fill_rect(x, y, thickness, h, colour)
        self.fill_rect(x + w - thickness, y, thickness, h, colour)

    def line(self, x0, y0, x1, y1, colour, thickness=1):
        """Bresenham line, with a square brush of the given thickness."""
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        half = thickness // 2
        while True:
            self.fill_rect(x0 - half, y0 - half, thickness, thickness, colour)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, colour):
        """Filled circle."""
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(r * r - dy * dy, 0)))
            self.fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, colour)

    def polygon(self, points, colour):
        """Filled polygon, scanline even-odd rule."""
        if len(points) < 3:
            return
        top = min(p[1] for p in points)
        bottom = max(p[1] for p in points)
        edges = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if y0 != y1:
                edges.append((x0, y0, x1, y1))
        for y in range(top, bottom + 1):
            xs = []
            for x0, y0, x1, y1 in edges:
                if min(y0, y1) <= y < max(y0, y1):
                    x = x0 + (y - y0) * (x1 - x0) / float(y1 - y0)
                    xs.append(x)
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.fill_rect(int(math.ceil(xs[i])), y,
                               int(math.floor(xs[i + 1])) - int(math.ceil(xs[i])) + 1,
                               1, colour)

    def text_width(self, text, scale):
        return len(text) * 6 * scale - scale if text else 0

    def text(self, x, y, text, scale, colour):
        """Draw text left-aligned at (x, y); returns the width drawn.

        The copy is written against the glyph table above, so an
        unknown character is a bug in the copy, not something to
        render as a blank: fail loudly while the page is being made.
        """
        cx = x
        for ch in text:
            glyph = FONT[ch]
            for row, bits in enumerate(glyph):
                for col, bit in enumerate(bits):
                    if bit == "1":
                        self.fill_rect(cx + col * scale, y + row * scale,
                                       scale, scale, colour)
            cx += 6 * scale
        return cx - x - scale if text else 0

    def text_right(self, x_right, y, text, scale, colour):
        """Draw text ending at x_right; returns the width drawn."""
        width = self.text_width(text, scale)
        self.text(x_right - width, y, text, scale, colour)
        return width

    def text_centred(self, cx, y, text, scale, colour):
        """Draw text centred on cx; returns the width drawn."""
        width = self.text_width(text, scale)
        self.text(cx - width // 2, y, text, scale, colour)
        return width

    def wrapped(self, text, scale, max_width):
        """Wrap text to fit max_width pixels, return a list of lines."""
        lines, cur = [], ""
        for word in text.split():
            trial = (cur + " " + word).strip()
            if self.text_width(trial, scale) <= max_width:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines

    def fit(self, text, scale, max_width):
        """Trim text at a word boundary so it fits max_width pixels."""
        if self.text_width(text, scale) <= max_width:
            return text
        words = text.split()
        out = ""
        for word in words:
            trial = (out + " " + word).strip()
            if self.text_width(trial, scale) <= max_width:
                out = trial
            else:
                break
        return out


# The 48 dispatches. Each tuple is (date, status, headline, detail,
# why, source, region, pin): the date the event happened or was first
# reported, the four-level status, the headline (result first), one
# line of detail, the WHY IT MATTERS line, the source, the region,
# and a map pin (place, longitude, latitude) or None. Copy is fitted
# to the columns it is drawn in: headlines to 32 characters, detail
# and WHY lines to the widths checked in the layout below.
STORIES = [
    ("3 DEC", "OFFICIAL", "KIM IN BEIJING AFTER 15 YEARS",
     "XI VOWS FIRM SUPPORT AND CLOSER TIES",
     "NORTH PIVOTS BACK TO BEIJING", "XINHUA", "E ASIA",
     ("BEIJING", 116, 40)),
    ("3 DEC", "CONFIRMED", "25 KILLED IN STRIKES ON UKRAINE",
     "9 IN KYIV, 6 AT KHARKIV BUS TERMINAL",
     "RUBIO: WAR COULD REACH NATO", "REUTERS", "E EUROPE",
     ("KYIV", 30, 50)),
    ("3 DEC", "CONFIRMED", "100+ DEAD OFF MAURITANIA",
     "ABOUT 300 ABOARD; TOLL MAY REACH 224",
     "WORST SEA TOLL OF THE YEAR", "AP", "W AFRICA",
     ("NOUADHIBOU", -17, 21)),
    ("1 DEC", "OFFICIAL", "BUFFETT DIES AT 96 IN OMAHA",
     "$20M FIRM GREW INTO $1.2TN BERKSHIRE",
     "AN ERA OF PATIENT MONEY ENDS", "BERKSHIRE", "N AMERICA",
     ("OMAHA", -96, 41)),
    ("3 DEC", "CLAIM", "IRAN SAYS MINES HIT TANKERS",
     "HORMUZ CLAIM; NO SHIP NAMED OR PROOF",
     "OIL PRICES JUMPED ON A CLAIM", "IRGC", "MIDEAST",
     ("HORMUZ", 56, 27)),
    ("3 DEC", "REPORTED", "POLAND ASKS NATO FOR AIR COVER",
     "WARSAW: 3 RUSSIAN MISSILES LANDED",
     "NATO MAY FIRE OVER UKRAINE", "1 OUTLET", "E EUROPE",
     ("WARSAW", 21, 52)),
    ("3 DEC", "OFFICIAL", "TRUMP SEEKS $1.5TN FOR DEFENSE",
     "CITES CHINA'S RECORD ARMS SPENDING",
     "A RECORD ASK TO CONGRESS", "WHITE HOUSE", "N AMERICA",
     ("WASHINGTON", -77, 39)),
    ("3 DEC", "CONFIRMED", "US CLEARS MILITARY AID TO SYRIA",
     "LATEST STEP TO NORMALISE TIES",
     "WASHINGTON BETS ON NEW SYRIA", "REUTERS", "MIDEAST",
     ("DAMASCUS", 36, 33)),
    ("3 DEC", "REPORTED", "GERMANY PLANS $7.3BN SPACE FORCE",
     "6.7BN EURO SPACE PLAN LEAKED",
     "THE ARMS RACE REACHES ORBIT", "REUTERS", "W EUROPE",
     ("BERLIN", 13, 52)),
    ("3 DEC", "CONFIRMED", "NVIDIA CHIPS REACHED CHINA: CEO",
     "HUANG ADMITS DIVERSION UNDER OATH",
     "EXPORT CURBS FACE A RECKONING", "REUTERS", "N AMERICA", None),
    ("3 DEC", "REPORTED", "CHINA TESTED SPACE WEAPON: US",
     "US WARNS ON BEIJING'S ORBIT ARSENAL",
     "ORBIT JOINS THE ARMS RACE", "1 OUTLET", "E ASIA", None),
    ("3 DEC", "OFFICIAL", "ISRAEL RAZES 6 SETTLER OUTPOSTS",
     "RARE WEST BANK CRACKDOWN, ARMY SAYS",
     "PRESSURE FROM EVERY SIDE", "IDF", "MIDEAST",
     ("WEST BANK", 35, 32)),
    ("3 DEC", "CONFIRMED", "ASSAD ADVISER HANDED TO FRANCE",
     "LEBANON EXTRADITES BASSAM HASSAN",
     "2013 SARIN CASE REACHES COURT", "REUTERS", "MIDEAST",
     ("BEIRUT", 36, 34)),
    ("3 DEC", "CONFIRMED", "UAE WALKS OUT OF SUDAN TALKS",
     "PEACE GROUP LOSES A KEY BROKER",
     "SUDAN'S WAR LOSES ITS MEDIATOR", "REUTERS", "MIDEAST",
     ("ABU DHABI", 54, 24)),
    ("3 DEC", "CONFIRMED", "BEIRUT PROTESTS, SECOND NIGHT",
     "HEZBOLLAH BACKERS FILL THE STREETS",
     "DISARMAMENT FIGHT SPILLS OUT", "REUTERS", "MIDEAST", None),
    ("3 DEC", "CONFIRMED", "NOBEL PEACE CHIEF LOSES TERM",
     "LABOUR PARTY GIVES NO REASON",
     "A QUIET OUSTING IN OSLO", "REUTERS", "W EUROPE",
     ("OSLO", 11, 60)),
    ("3 DEC", "CONFIRMED", "EPSTEIN ESTATE: $35M DEAL OK'D",
     "JUDGE APPROVES PAYMENTS TO ACCUSERS",
     "ONE LEGAL CHAPTER CLOSES", "AP", "N AMERICA", None),
    ("3 DEC", "CONFIRMED", "EPSTEIN BILL REACHES TRUMP",
     "SENATE PASSES THE RELEASE BILL",
     "PRESSURE OVER FILES PEAKS", "AP", "N AMERICA", None),
    ("3 DEC", "CONFIRMED", "SINDAROV LEADS TITLE MATCH BY 2",
     "GUKESH DRAWS GAME 7, HALTS THE SLIDE",
     "THE CHAMPION MUST WIN SOON", "FIDE", "C ASIA", None),
    ("3 DEC", "REPORTED", "UK SUMMONS CHINA ENVOY",
     "ALLEGED BATON THREAT TO PROTESTERS",
     "NEW SPARK IN UK-CHINA TIES", "1 OUTLET", "W EUROPE",
     ("LONDON", 0, 51)),
    ("3 DEC", "CONFIRMED", "DUTCH PM RAPS ASML CURB PLAN",
     "CALLS US PLAN EXTREMELY UNWISE",
     "EUROPE'S CHIP FIGHT WIDENS", "REUTERS", "W EUROPE", None),
    ("3 DEC", "REPORTED", "AI HACKERS BREACH CANADA SITES",
     "FOREIGN AFFAIRS PORTAL BREACHED",
     "AI BECOMES A BREAK-IN TOOL", "1 OUTLET", "N AMERICA",
     ("OTTAWA", -76, 45)),
    ("3 DEC", "REPORTED", "AI CRACKS UK CYBER EXAM",
     "OPENAI MODELS PASS THE TOUGHEST TEST",
     "DEFENDERS GET A NEW WEAPON", "1 OUTLET", "W EUROPE", None),
    ("3 DEC", "REPORTED", "FRANCE POVERTY AT 20-YEAR HIGH",
     "MILLIONS STRUGGLE BEFORE THE VOTE",
     "COST OF LIVING SETS THE VOTE", "1 OUTLET", "W EUROPE",
     ("PARIS", 2, 49)),
    ("3 DEC", "OFFICIAL", "LA WARNED OF FLASH FLOODS",
     "EMERGENCY ALERTS AS STORM NEARS",
     "BURN SCARS FACE A SOAKING", "AUTHORITIES", "N AMERICA",
     ("LOS ANGELES", -118, 34)),
    ("3 DEC", "CONFIRMED", "RADAR MISSED THE KILLER DRONE",
     "6 US TROOPS DIED IN KUWAIT IN MARCH",
     "A KNOWN GAP COST SIX LIVES", "AP", "MIDEAST",
     ("KUWAIT", 48, 29)),
    ("3 DEC", "OFFICIAL", "SENEGAL ASKS TIKTOK TO ACT",
     "POLICE SEEK REMOVAL OF BOAT VIDEOS",
     "RECRUITING MOVES TO VIDEO", "POLICE", "W AFRICA",
     ("DAKAR", -17, 15)),
    ("3 DEC", "OFFICIAL", "INDIA VOTES 850-SEAT PARLIAMENT",
     "363 VOTES; 33% OF SEATS FOR WOMEN",
     "A NEW MAP FOR A GENERATION", "PARLIAMENT", "S ASIA",
     ("DELHI", 77, 29)),
    ("3 DEC", "CONFIRMED", "SENSEX FALLS 852 TO 83,630",
     "SECOND DAY DOWN; NIFTY OFF 223",
     "OIL AND RATES BITE ASIA", "BSE", "S ASIA",
     ("MUMBAI", 73, 19)),
    ("3 DEC", "CONFIRMED", "TATA PUTS RS115BN IN AIR INDIA",
     "AFTER A RS222BN ANNUAL LOSS",
     "THE TATAS DOUBLE DOWN", "PRESS", "S ASIA", None),
    ("3 DEC", "CONFIRMED", "RUPEE SLIDES 55 PAISE TO 92.97",
     "STEEPEST FALL BEFORE RBI DECISION",
     "OIL SQUEEZES INDIA'S RUPEE", "WIRES", "S ASIA", None),
    ("3 DEC", "OFFICIAL", "ACCENTURE-JIO $480M AI VENTURE",
     "EACH SIDE PUTS IN $240M",
     "INDIA'S BIGGEST AI BET YET", "COMPANIES", "S ASIA", None),
    ("2 DEC", "OFFICIAL", "US PAYROLLS ADD ONLY 76,000",
     "NOVEMBER MISSES THE 80,000 FORECAST",
     "JOBS COOL AS FED TURNS HAWKISH", "ADP", "N AMERICA", None),
    ("3 DEC", "CONFIRMED", "92% ODDS ON A FED HIKE DEC 9",
     "MARKETS BRACE FOR 25BP MORE",
     "CHEAP MONEY ERA STAYS OVER", "FEDWATCH", "N AMERICA", None),
    ("3 DEC", "CONFIRMED", "US 10-YEAR YIELD TOPS 5%",
     "30-YEAR AT 5.42%; DOLLAR NEARS 105",
     "EVERY LOAN GETS PRICIER", "MARKETS", "N AMERICA", None),
    ("2 DEC", "CONFIRMED", "DOW UP 0.63% AT 51,257",
     "S&P FLAT; NASDAQ DOWN 0.45%",
     "OLD ECONOMY LEADS A NERVOUS DAY", "WIRES", "N AMERICA", None),
    ("3 DEC", "CONFIRMED", "GOLD HOLDS NEAR $3,680",
     "UP 1.4% WEDNESDAY; SILVER $44.50",
     "HAVENS BID DESPITE HIGH RATES", "MARKETS", "GLOBAL", None),
    ("3 DEC", "CONFIRMED", "BRENT HOLDS ABOVE $95",
     "GAINED ON HORMUZ SUPPLY FEARS",
     "A GULF RISK PREMIUM IS BACK", "MARKETS", "GLOBAL", None),
    ("3 DEC", "OFFICIAL", "SPACEX REVENUE UP 161%",
     "Q3 SALES HIT $14.58BN, IT SAYS",
     "THE LAUNCH GIANT PULLS AWAY", "SPACEX", "N AMERICA", None),
    ("3 DEC", "OFFICIAL", "'SLOPAGANDA' IS WORD OF THE YEAR",
     "OXFORD PICKS THE AI PROPAGANDA WORD",
     "THE DICTIONARY NAMES A POISON", "OUP", "W EUROPE", None),
    ("3 DEC", "REPORTED", "MICHAEL CAINE DIES AT 93",
     "TWO OSCARS ACROSS A LIFETIME OF FILM",
     "A SCREEN KNIGHT IS GONE", "1 OUTLET", "W EUROPE", None),
    ("3 DEC", "REPORTED", "EISENKOT NEARS ISRAEL PM DEAL",
     "EX-ARMY CHIEF: COALITION IS CLOSE",
     "NETANYAHU FACES A CHALLENGER", "1 OUTLET", "MIDEAST", None),
    ("3 DEC", "REPORTED", "UK PARLIAMENT BANS SMART GLASSES",
     "PRIVACY FEARS BAR THEM FROM CHAMBER",
     "WESTMINSTER DRAWS A LINE", "1 OUTLET", "W EUROPE", None),
    ("3 DEC", "REPORTED", "SENT TO WAR BY A FACTORY JOB",
     "CAMBODIAN MAN SENT TO UKRAINE WAR",
     "MOSCOW'S MANPOWER HUNT SPREADS", "AP", "SE ASIA",
     ("PHNOM PENH", 105, 12)),
    ("3 DEC", "CONFIRMED", "NEWCASTLE 2-1 MANCHESTER UNITED",
     "BARNES TWICE; UNITED WINLESS IN 11",
     "POCHETTINO SINKS LOWER", "BBC", "W EUROPE",
     ("NEWCASTLE", -2, 55)),
    ("3 DEC", "CONFIRMED", "CHELSEA 2-1 PALACE AT THE DEATH",
     "TWO STOPPAGE-TIME GOALS FLIP IT",
     "PALACE LEFT BOTTOM OF THE TABLE", "TIMES", "W EUROPE", None),
    ("3 DEC", "CONFIRMED", "ARSENAL HELD 1-1 AT BRENTFORD",
     "OUATTARA LEVELS IN THE 88TH MINUTE",
     "LEADERS STAY 4 CLEAR ANYWAY", "TIMES", "W EUROPE", None),
    ("3 DEC", "CONFIRMED", "CITY 2-0 LEEDS; LIVERPOOL 2-1",
     "HAALAND 2ND ON CITY'S ALL-TIME LIST",
     "THE CHASE PACK KEEPS PACE", "TIMES", "W EUROPE", None),
]

# The day in UTC. Only clock times the day's reporting states, or
# fixed points of the day (market closes, kick-offs), are printed.
TIMELINE = [
    ("00:00", "THE DAY OPENS", "FIRST EDITIONS IN THE PACIFIC"),
    ("10:00", "MUMBAI CLOSE", "SENSEX DOWN 852 AT 83,630"),
    ("13:15", "WASHINGTON DATA", "PAYROLLS ADD 76,000 (ADP)"),
    ("15:00", "SENATE HEARING", "NVIDIA'S HUANG TESTIFIES"),
    ("19:30", "KICK-OFFS", "FOUR PREMIER LEAGUE GAMES"),
    ("20:15", "LATE KICK-OFFS", "BRENTFORD V ARSENAL + 3 MORE"),
    ("21:00", "NEW YORK CLOSE", "WALL STREET SHUTS THE DAY"),
]

# The day in numbers: six figures, each carried by a dispatch above.
NUMBERS = [
    ("25", "KILLED IN UKRAINE"),
    ("100+", "DEAD OFF MAURITANIA"),
    ("$1.5TN", "TRUMP'S DEFENSE ASK"),
    ("363", "VOTES FOR INDIA'S SEAT BILL"),
    ("852", "SENSEX POINTS LOST"),
    ("92%", "ODDS OF A FED HIKE"),
]

# The closeboard: the day's market figures, each from the reporting
# named in the dispatches (stock wires and the market press).
CLOSEBOARD = [
    "DOW 51,257 +0.63%",
    "S&P 500 7,401 -0.04%",
    "NASDAQ 24,689 -0.45%",
    "BRENT $95.43 (2 DEC)",
    "GOLD $3,680 / OZ",
    "SILVER $44.50 / OZ",
    "SENSEX 83,631 -852",
    "NIFTY 25,670 -223",
    "RUPEE 92.97 / $",
    "10-YEAR YIELD 5.08%",
    "FED HIKE ODDS 92%",
]

DATE_CHECK = (
    "LEFT OUT AS NOT 3 DEC NEWS: THE YEN THROUGH 160 AND CHINA'S "
    "YUAN FIXING (BOTH 2 DEC); WALL STREET'S 1 DEC CLOSE. NOT YET "
    "NEWS: SPACEX'S NEXT BOOSTER FLIGHT (4 DEC), THE US JOBS REPORT "
    "(FRIDAY) AND THE FED'S RATE CALL (9 DEC). CARRIED WITH OLDER "
    "DATES PRINTED: BUFFETT (4), THE BOAT (3), US PAYROLLS (33) AND "
    "THE DOW (36). NO UNPROVEN HOUR IS PRINTED AS A TIME."
)

ABOUT_PAGE = (
    "ONE PAGE, ONE DAY. EVERY STORY HAPPENED, OR WAS FIRST "
    "REPORTED, ON THURSDAY 3 DECEMBER 2026 IN SOME TIME ZONE, "
    "EXCEPT WHERE AN OLDER DATE IS PRINTED. DRAWN IN CODE. NO "
    "PHOTOS, NO WIRE COPY REPRINTED."
)

# Coarse world outlines as (longitude, latitude) polygons, drawn on
# an equirectangular grid. Schematic on purpose: the pins carry the
# geography, the shapes only have to read as the world.
LANDMASS = [
    # North America
    [(-168, 66), (-152, 70), (-140, 71), (-130, 70), (-120, 71),
     (-110, 68), (-100, 69), (-95, 69), (-90, 68), (-85, 66),
     (-82, 66), (-80, 62), (-78, 58), (-72, 60), (-65, 58),
     (-68, 52), (-64, 49), (-70, 45), (-70, 42), (-74, 39),
     (-75, 37), (-76, 34), (-79, 32), (-80, 31), (-81, 25),
     (-82, 27), (-84, 29), (-87, 30), (-90, 29), (-93, 29),
     (-96, 28), (-97, 25), (-97, 21), (-95, 18), (-94, 17),
     (-91, 18), (-88, 15), (-86, 12), (-83, 9), (-79, 9),
     (-82, 8), (-85, 11), (-89, 13), (-92, 14), (-95, 16),
     (-97, 15), (-101, 17), (-104, 19), (-106, 22), (-109, 24),
     (-112, 27), (-114, 30), (-117, 33), (-121, 34), (-123, 38),
     (-124, 43), (-124, 47), (-128, 51), (-133, 56), (-140, 59),
     (-152, 58), (-158, 56), (-164, 59)],
    # Greenland
    [(-46, 59), (-42, 61), (-38, 64), (-32, 67), (-28, 69),
     (-22, 70), (-19, 74), (-22, 77), (-28, 79), (-38, 80),
     (-52, 79), (-60, 77), (-64, 74), (-62, 70), (-58, 66),
     (-55, 62), (-52, 60)],
    # South America
    [(-78, 8), (-75, 10), (-71, 12), (-67, 11), (-62, 10),
     (-58, 8), (-54, 6), (-51, 4), (-50, 1), (-46, -1),
     (-42, -3), (-37, -6), (-35, -8), (-37, -11), (-39, -14),
     (-39, -18), (-41, -22), (-46, -24), (-49, -28), (-52, -32),
     (-56, -34), (-59, -36), (-62, -39), (-63, -41), (-65, -44),
     (-65, -47), (-66, -50), (-67, -52), (-68, -54), (-70, -54),
     (-72, -53), (-73, -50), (-74, -47), (-73, -42), (-73, -37),
     (-72, -33), (-71, -29), (-70, -24), (-70, -19), (-73, -16),
     (-76, -14), (-78, -10), (-80, -6), (-81, -3), (-80, 1),
     (-78, 3), (-77, 5)],
    # Africa
    [(-6, 35), (-2, 35), (3, 36), (9, 37), (11, 34), (19, 32),
     (25, 32), (30, 31), (32, 30), (33, 28), (34, 26), (36, 23),
     (38, 21), (39, 18), (40, 15), (42, 13), (43, 12), (46, 11),
     (50, 11), (51, 12), (48, 9), (45, 5), (42, 0), (41, -4),
     (40, -9), (39, -14), (37, -18), (36, -21), (34, -25),
     (31, -29), (27, -33), (21, -34), (18, -33), (17, -31),
     (15, -27), (13, -21), (12, -16), (13, -11), (11, -6),
     (9, -2), (9, 1), (7, 4), (3, 6), (-2, 5), (-6, 5),
     (-10, 6), (-13, 8), (-16, 11), (-17, 14), (-17, 17),
     (-16, 21), (-16, 25), (-14, 27), (-11, 29), (-9, 31),
     (-7, 33)],
    # Eurasia, Iberia to Kamchatka and back along the south coast
    [(-9, 37), (-9, 39), (-9, 43), (-6, 44), (-2, 44), (-1, 46),
     (-4, 48), (-1, 49), (2, 50), (5, 51), (7, 53), (8, 55),
     (8, 57), (10, 58), (14, 55), (18, 55), (20, 54), (22, 55),
     (21, 58), (19, 59), (21, 60), (23, 60), (25, 60), (24, 62),
     (22, 64), (24, 66), (28, 66), (32, 66), (36, 65), (41, 66),
     (46, 67), (52, 68), (60, 68), (68, 69), (76, 69), (86, 70),
     (96, 70), (106, 71), (116, 71), (126, 72), (136, 72),
     (146, 71), (156, 70), (166, 69), (176, 68), (178, 65),
     (174, 62), (169, 60), (161, 57), (156, 53), (151, 49),
     (145, 47), (142, 44), (141, 41), (139, 38), (136, 35),
     (133, 34), (130, 33), (127, 34), (126, 37), (123, 38),
     (121, 37), (120, 34), (121, 31), (120, 28), (117, 25),
     (113, 22), (109, 20), (108, 17), (109, 14), (108, 11),
     (106, 8), (104, 6), (101, 6), (99, 9), (98, 13), (96, 16),
     (93, 16), (91, 18), (90, 22), (88, 22), (87, 21), (85, 20),
     (82, 17), (80, 14), (79, 11), (77, 8), (76, 10), (74, 13),
     (73, 17), (72, 20), (70, 22), (67, 23), (65, 25), (62, 25),
     (59, 25), (57, 26), (55, 26), (52, 28), (50, 29), (49, 29),
     (51, 27), (53, 26), (55, 25), (57, 24), (59, 22), (58, 20),
     (56, 18), (54, 17), (52, 15), (49, 13), (46, 12), (44, 12),
     (43, 13), (42, 15), (40, 18), (38, 21), (36, 24), (35, 28),
     (36, 31), (36, 36), (33, 36), (30, 36), (27, 37), (27, 35),
     (24, 36), (23, 35), (22, 37), (19, 40), (19, 42), (16, 39),
     (15, 38), (13, 39), (12, 41), (10, 44), (8, 44), (6, 43),
     (3, 43), (0, 40), (-2, 37), (-5, 36), (-8, 37)],
    # Britain
    [(-5, 50), (-4, 51), (-3, 53), (-4, 55), (-6, 56), (-5, 58),
     (-3, 58), (-2, 57), (-1, 55), (0, 53), (1, 52), (1, 51)],
    # Japan
    [(130, 31), (131, 33), (133, 34), (135, 34), (137, 35),
     (139, 36), (140, 37), (141, 39), (141, 41), (142, 43),
     (143, 44), (141, 45), (140, 43), (139, 40), (138, 37),
     (136, 35), (134, 34), (132, 33), (130, 32)],
    # Indonesia and New Guinea
    [(95, 3), (102, 4), (103, 1), (97, -1)],
    [(105, -6), (114, -7), (114, -8), (105, -8)],
    [(109, 2), (117, 3), (119, 0), (116, -3), (110, -2)],
    [(119, 0), (123, 0), (121, -3), (119, -2)],
    [(131, -1), (138, -2), (145, -4), (146, -6), (140, -5),
     (133, -3)],
    # Australia
    [(114, -22), (113, -26), (114, -30), (115, -33), (117, -35),
     (121, -34), (125, -33), (129, -32), (132, -32), (134, -33),
     (136, -35), (137, -35), (139, -37), (141, -38), (144, -38),
     (146, -39), (147, -38), (149, -37), (150, -36), (151, -34),
     (153, -31), (153, -27), (152, -25), (150, -23), (147, -20),
     (145, -17), (143, -15), (142, -13), (142, -11), (141, -13),
     (140, -18), (139, -20), (137, -16), (136, -15), (135, -13),
     (133, -12), (131, -12), (129, -13), (127, -14), (125, -16),
     (123, -17), (121, -19), (119, -20), (117, -21)],
    # Madagascar
    [(44, -16), (47, -14), (50, -16), (49, -19), (47, -22),
     (46, -24), (45, -25), (44, -23), (43, -20), (43, -17)],
    # New Zealand
    [(167, -45), (171, -42), (173, -40), (175, -38), (177, -37),
     (176, -39), (174, -41), (172, -43), (169, -46), (167, -46)],
]


def section_head(cv, x, y, width, title, colour=INK):
    """A column section header: the title and a hairline under it."""
    cv.text(x, y, title, 1, colour)
    cv.fill_rect(x, y + 10, width, 1, HAIR)


def draw_story(cv, x, y, width, number, story):
    """One dispatch: number and headline with its status chip, then
    the dated detail line, then WHY IT MATTERS with its source."""
    date, status, headline, detail, why, source, _region, _pin = story
    cv.text(x, y, "%02d" % number, 1, RED)
    chip_w = len(status) * 6 + 6
    cv.fill_rect(x + width - chip_w, y - 1, chip_w, 9, CHIP[status])
    cv.text(x + width - chip_w + 3, y, status, 1, (255, 255, 255))
    head = cv.fit(headline, 1, width - 18 - chip_w - 4)
    cv.text(x + 18, y, head, 1, INK)
    line2 = cv.fit(date + " | " + detail, 1, width)
    cv.text(x, y + 10, line2, 1, GREY)
    cv.text(x, y + 20, "WHY:", 1, RED)
    src = "(" + source + ")"
    src_w = cv.text_width(src, 1)
    why_fit = cv.fit(why, 1, width - 30 - src_w - 4)
    cv.text(x + 30, y + 20, why_fit, 1, INK)
    cv.text_right(x + width, y + 20, src, 1, GREY)
    cv.fill_rect(x, y + 31, width, 1, HAIR)


def draw_map(cv, x, y, width, height):
    """The world in one box: sea, coarse landmasses, a graticule,
    and a red numbered pin for every story that carries one."""
    cv.fill_rect(x, y, width, height, SEA)
    for lon in range(-150, 151, 30):
        gx = x + int((lon + 180) / 360.0 * width)
        cv.fill_rect(gx, y, 1, height, (203, 214, 224))
    for lat in (60, 30, 0, -30):
        gy = y + int((82 - lat) / 140.0 * height)
        cv.fill_rect(x, gy, width, 1, (203, 214, 224))

    def project(lon, lat):
        return (x + int((lon + 180) / 360.0 * width),
                y + int((82 - lat) / 140.0 * height))

    for outline in LANDMASS:
        cv.polygon([project(lon, lat) for lon, lat in outline], LAND)
    offsets = {
        2: (7, -11), 5: (6, 5), 6: (5, 3), 7: (5, 3), 8: (5, -9),
        9: (-17, 3),
        12: (-16, 3), 13: (-4, 8), 14: (-15, 5), 16: (5, -9),
        20: (6, 6), 22: (5, -9), 24: (-16, 9), 26: (-24, -8),
        27: (5, 3), 29: (-27, 2), 45: (-14, -9),
    }
    for number, story in enumerate(STORIES, 1):
        pin = story[7]
        if pin is None:
            continue
        _name, lon, lat = pin
        px, py = project(lon, lat)
        cv.disc(px, py, 3, RED)
        dx, dy = offsets.get(number, (5, -3))
        label = str(number)
        # A paper halo behind each number keeps it legible where
        # pins crowd together, as they do over Europe.
        cv.fill_rect(px + dx - 1, py + dy - 1,
                     cv.text_width(label, 1) + 2, 9, PAPER)
        cv.text(px + dx, py + dy, label, 1, RED)
    cv.rect(x, y, width, height, INK, 1)


def build_front_page():
    cv = Canvas(W, H, PAPER)
    regions = []
    for story in STORIES:
        if story[6] not in regions:
            regions.append(story[6])

    # Top strip: the paper's promise, with the counts it must keep.
    cv.fill_rect(0, 0, W, 17, NAVY)
    cv.text(12, 5, "THE WORLD ON ONE PAGE", 1, (255, 255, 255))
    strip = "%d DATED STORIES - %d REGIONS - STATUS AND SOURCE ON EVERY STORY" % (
        len(STORIES), len(regions))
    cv.text_right(W - 12, 5, strip, 1, (255, 255, 255))

    # Masthead: the day, then the four leads as a red kicker.
    cv.text_centred(W // 2, 27, "THURSDAY 3 DECEMBER 2026", 5, INK)
    kicker = ("KIM IN BEIJING - 25 KILLED IN UKRAINE - 100+ DEAD AT SEA"
              " - BUFFETT DIES AT 96")
    cv.text_centred(W // 2, 70, kicker, 2, RED)
    cv.fill_rect(12, 90, W - 24, 3, INK)
    cv.fill_rect(12, 96, W - 24, 1, INK)

    top, bottom = 106, 950

    # Left column: map, pin list, date check, about, regions, wires.
    lx, lw = 12, 240
    section_head(cv, lx, top, lw, "WHERE IT HAPPENED")
    cv.text_right(lx + lw, top, "PINS = STORY NOS", 1, GREY)
    draw_map(cv, lx, top + 16, lw, 200)
    section_head(cv, lx, top + 228, lw, "PIN LIST")
    pins = [(n, s[7][0]) for n, s in enumerate(STORIES, 1)
            if s[7] is not None]
    for i, (number, name) in enumerate(pins):
        px = lx + (i % 2) * (lw // 2)
        py = top + 242 + (i // 2) * 10
        cv.text(px, py, "%d %s" % (number, name), 1, GREY)
    dy = top + 242 + ((len(pins) + 1) // 2) * 10 + 8
    cv.fill_rect(lx, dy, lw, 11, RED)
    cv.text(lx + 4, dy + 2, "DATE CHECK", 1, (255, 255, 255))
    lines = cv.wrapped(DATE_CHECK, 1, lw - 16)
    for i, ln in enumerate(lines):
        cv.text(lx + 8, dy + 17 + i * 9, ln, 1, INK)
    box_h = 17 + len(lines) * 9 + 5
    cv.rect(lx, dy, lw, box_h, RED, 1)
    ay = dy + box_h + 12
    section_head(cv, lx, ay, lw, "ABOUT THIS PAGE")
    for i, ln in enumerate(cv.wrapped(ABOUT_PAGE, 1, lw - 8)):
        cv.text(lx + 4, ay + 16 + i * 9, ln, 1, GREY)
    ry = ay + 16 + len(cv.wrapped(ABOUT_PAGE, 1, lw - 8)) * 9 + 10
    section_head(cv, lx, ry, lw, "STORIES BY REGION")
    counts = sorted(((sum(1 for s in STORIES if s[6] == r), r)
                     for r in regions), reverse=True)
    for i, (count, name) in enumerate(counts):
        px = lx + (i % 2) * (lw // 2)
        py = ry + 16 + (i // 2) * 10
        cv.text(px, py, "%s %d" % (name, count), 1, GREY)
    wy = ry + 16 + ((len(counts) + 1) // 2) * 10 + 10
    section_head(cv, lx, wy, lw, "WIRES AND SOURCES")
    wires = ("REUTERS - AP - BBC - XINHUA - KCNA - THE TIMES - "
             "BUSINESSLINE - ADP - BSE - BERKSHIRE HATHAWAY - FIDE - "
             "OXFORD UNIVERSITY PRESS - GERMAN MEDIA CONSORTIUM")
    for i, ln in enumerate(cv.wrapped(wires, 1, lw - 8)):
        cv.text(lx + 4, wy + 16 + i * 9, ln, 1, GREY)

    # Centre: the wire itself, 24 dispatches down each sub-column.
    cx0, cw, gutter = 264, 268, 8
    cv.text(cx0, top, "THE WIRE", 2, INK)
    cv.text_right(cx0 + 2 * cw + gutter, top + 3,
                  "48 DISPATCHES - NUMBERED AS PINNED", 1, GREY)
    cv.fill_rect(cx0, top + 16, 2 * cw + gutter, 1, HAIR)
    for i, story in enumerate(STORIES):
        col = 0 if i < 24 else 1
        row = i if i < 24 else i - 24
        draw_story(cv, cx0 + col * (cw + gutter), top + 24 + row * 34,
                   cw, i + 1, story)

    # Right column: the day in UTC, in numbers, and the closeboard.
    rx, rw = 824, 188
    section_head(cv, rx, top, rw, "THURSDAY IN UTC")
    ty = top + 18
    for time, label, desc in TIMELINE:
        cv.text(rx, ty, time, 1, RED)
        cv.text(rx + 36, ty, label, 1, INK)
        cv.text(rx, ty + 10, cv.fit(desc, 1, rw), 1, GREY)
        ty += 24
    ny = ty + 6
    section_head(cv, rx, ny, rw, "THE DAY IN NUMBERS")
    ty = ny + 16
    for figure, label in NUMBERS:
        cv.text(rx, ty, figure, 3, NAVY)
        cv.text(rx, ty + 24, cv.fit(label, 1, rw), 1, GREY)
        ty += 40
    cy = ty + 6
    section_head(cv, rx, cy, rw, "CLOSEBOARD")
    ty = cy + 16
    for ln in CLOSEBOARD:
        cv.text(rx, ty, ln, 1, GREY)
        ty += 10
    ay2 = ty + 8
    section_head(cv, rx, ay2, rw, "THE AUDIT")
    tally = {}
    for story in STORIES:
        tally[story[1]] = tally.get(story[1], 0) + 1
    ty = ay2 + 16
    for status in ("OFFICIAL", "CONFIRMED", "REPORTED", "CLAIM"):
        cv.fill_rect(rx, ty, 8, 8, CHIP[status])
        cv.text(rx + 13, ty + 1, "%s %d" % (status, tally[status]),
                1, INK)
        ty += 13
    gy = ty + 8
    section_head(cv, rx, gy, rw, "THE DIARY AHEAD")
    diary = ("4 DEC: SPACEX BOOSTER FLIGHT TARGETED. FRI: US NOVEMBER "
             "JOBS REPORT. 9 DEC: THE FED DECIDES RATES.")
    for i, ln in enumerate(cv.wrapped(diary, 1, rw - 4)):
        cv.text(rx + 2, gy + 16 + i * 9, ln, 1, GREY)

    # Column rules and the footer: the status key, in full.
    cv.fill_rect(258, top, 1, bottom - top, HAIR)
    cv.fill_rect(818, top, 1, bottom - top, HAIR)
    cv.fill_rect(12, 956, W - 24, 2, INK)
    legend = ("OFFICIAL: AN AUTHORITY'S OWN WORD OR COUNT - CONFIRMED: "
              "TWO OR MORE OUTLETS - REPORTED: ONE OUTLET OR MONITOR - "
              "CLAIM: ONE SIDE'S WORD, UNVERIFIED")
    cv.text(12, 966, legend, 1, INK)
    cv.text(12, 978,
            "TIMES UTC - DATES ARE THE DAY EACH EVENT HAPPENED OR WAS "
            "FIRST REPORTED - SOURCES IN BRACKETS AFTER EACH WHY LINE",
            1, GREY)
    cv.text(12, 994, "THE WORLD ON ONE PAGE - DRAWN IN CODE", 1, GREY)
    cv.text_right(W - 12, 994, "THURSDAY 3 DECEMBER 2026", 1, GREY)
    return cv


def png_bytes(cv):
    """Encode the canvas as a deterministic true-colour PNG."""
    raw = bytearray()
    for y in range(cv.height):
        raw.append(0)  # filter: none, every row alike
        base = y * cv.width * 3
        raw += cv.pixels[base:base + cv.width * 3]
    compressed = zlib.compress(bytes(raw), 9)

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", cv.width, cv.height,
                                      8, 2, 0, 0, 0))
    for i in range(0, len(compressed), 65536):
        png += chunk(b"IDAT", compressed[i:i + 65536])
    png += chunk(b"IEND", b"")
    return png


def destination():
    directory = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    return directory, os.path.join(directory, "entry.png")


def publish():
    """Draw the front page and write it to entry.png, deterministically."""
    data = png_bytes(build_front_page())
    if len(data) > SIZE_LIMIT:
        raise SystemExit("entry.png is over the 1 MiB limit: %d bytes"
                         % len(data))
    directory, target = destination()
    os.makedirs(directory, exist_ok=True)
    with open(target, "wb") as handle:
        handle.write(data)
    # Never chmod the output directory: the grader runs this program
    # as a different user on a directory it does not own, so a chmod
    # there would fail the run. Only chmod the file we created, and
    # tolerate a permission error there as well.
    try:
        os.chmod(target, 0o644)
    except PermissionError:
        pass
    published = os.path.getsize(target)
    if published != len(data):
        raise SystemExit("entry.png size mismatch: %d vs %d"
                         % (published, len(data)))
    print("wrote %s (%d bytes)" % (target, len(data)))


if __name__ == "__main__":
    publish()
