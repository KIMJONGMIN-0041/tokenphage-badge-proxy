"""Use this fork's own usage snapshots instead of the TokenPhage API numbers.

Two snapshots are committed to `tokenphage/` by scheduled jobs:

* `badge-usage.json`  - the PC collector (Codex, Claude Code and Antigravity logs on the PC)
* `server-usage.json` - the Docker server collector (same parsers, cumulative ledger)

When both files exist, `localize()` rewrites the API's `claude`, `odometer-claude`
and `grass-claude` SVGs with the combined numbers. The character art, stages and
scenes are then rendered by the unchanged upstream code. Without the files the
API badges are used as they are.
"""
from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

DATA_DIR = Path(__file__).with_name("tokenphage")
PC_PATH = DATA_DIR / "badge-usage.json"
SERVER_PATH = DATA_DIR / "server-usage.json"
KST = timezone(timedelta(hours=9))
BIBLE_TOKENS = 1_150_000  # TokenPhage's scale for one copy of the Bible
MS_PER_HOUR = 3_600_000
SVG_NS = "http://www.w3.org/2000/svg"

# Upstream TokenPhage colors by daily level (chiikawa.CLAUDE_BAR_LEVELS / GRASS_CELL_LEVELS).
BAR_COLORS = {0: "#1e293b", 1: "#3a1e10", 2: "#6b3a1f", 3: "#a55733", 4: "#d97757", 5: "#ffb38d"}
CELL_COLORS = {0: "#1c2536", 1: "#5a2f1e", 2: "#8a3a1f", 3: "#c05a30", 4: "#e58a5f", 5: "#f6c9a8"}
CELL_LEVELS = {color: level for level, color in CELL_COLORS.items()}

# The API's 3x5 pixel font for the yearly total (2, 5, 0, 1, 3, 9 and the comma are copied from it).
PIXEL_GLYPHS = {
    "0": ("###", "#.#", "#.#", "#.#", "###"),
    "1": (".#.", "##.", ".#.", ".#.", "###"),
    "2": ("###", "..#", "###", "#..", "###"),
    "3": ("###", "..#", "###", "..#", "###"),
    "4": ("#.#", "#.#", "###", "..#", "..#"),
    "5": ("###", "#..", "###", "..#", "###"),
    "6": ("###", "#..", "###", "#.#", "###"),
    "7": ("###", "..#", "..#", "..#", "..#"),
    "8": ("###", "#.#", "###", "#.#", "###"),
    "9": ("###", "#.#", "###", "..#", "###"),
    ",": ("..", "..", "..", ".#", ".#", "#."),
}
PIXEL = 3.6575  # cell pitch in the API's yearly total

# Antigravity logs name the reasoning effort as part of the model (gemini-4-neon-xhigh,
# claude-opus-5-5-high). Those are one model, so the ranking drops the suffix.
# "-max" is left alone: names such as gpt-5.1-codex-max are separate models.
EFFORT_SUFFIX = re.compile(r"-(?:minimal|low|medium|high|xhigh)$")


def model_name(model):
    return EFFORT_SUFFIX.sub("", model)


def tag(name):
    return f"{{{SVG_NS}}}{name}"


def compact(tokens):
    for unit, scale in (("T", 10**12), ("B", 10**9), ("M", 10**6), ("K", 10**3)):
        if tokens >= scale:
            return f"{tokens / scale:.1f}{unit}"
    return str(tokens)


def _int(value, name):
    if type(value) is not int or value < 0:
        raise ValueError(f"Invalid {name}")
    return value


def load_usage():
    """Combine the PC and server snapshots, or return None when they are not both present."""
    if not (PC_PATH.is_file() and SERVER_PATH.is_file()):
        return None
    pc = json.loads(PC_PATH.read_text(encoding="utf-8"))
    server = json.loads(SERVER_PATH.read_text(encoding="utf-8"))

    pc_cache_reads = _int(pc["cacheReadTokens"], "PC cache reads")
    pc_total = (_int(pc["pcCodexTokens"], "PC Codex tokens") + _int(pc["pcClaudeTokens"], "PC Claude tokens")
                + _int(pc.get("pcAntigravityTokens", 0), "PC Antigravity tokens") - pc_cache_reads)
    pc_inputs = _int(pc["inputTokens"], "PC input tokens")
    server_total = _int(server["totalTokens"], "server total")
    server_writes = _int(server["cacheWriteTokens"], "server cache writes")
    server_reads = _int(server["cacheReadTokens"], "server cache reads")
    server_uncached = _int(server["uncachedInputTokens"], "server input")
    if server_total != server_uncached + _int(server["outputTokens"], "server output") + server_writes:
        raise ValueError("Server totals do not add up")

    models = {}
    for row in [*pc["modelTotals"], *server["modelTotals"]]:
        model = model_name(row["model"])
        models[model] = models.get(model, 0) + _int(row["tokens"], "model tokens")
    if sum(row["tokens"] for row in pc["modelTotals"]) != pc_total:
        raise ValueError("PC model totals do not match the PC total")

    pc_daily = pc["dailyTokens"]
    if len(pc_daily) != 30:
        raise ValueError("Expected 30 days of PC usage")
    pc_end = date.fromisoformat(pc["collectedDate"])
    pc_days = {pc_end - timedelta(days=29 - i): _int(n, "PC daily tokens") for i, n in enumerate(pc_daily)}
    server_days = {date.fromisoformat(d): _int(n, "server daily tokens") for d, n in server["dailyTotals"].items()}
    if sum(server_days.values()) != server_total:
        raise ValueError("Server daily totals do not match the server total")

    inputs = pc_inputs + server_uncached + server_writes + server_reads
    runtime = pc.get("pcAgentRuntimeMs")
    today = datetime.now(KST).date()
    year_ago = today - timedelta(days=365)
    return {
        "total": pc_total + server_total,
        "pc_total": pc_total,
        "server_total": server_total,
        # PC snapshots only carry 30 days, so the PC part counts its whole log history.
        "year_total": pc_total + sum(n for d, n in server_days.items() if d > year_ago),
        "cache_hit_rate": (pc_cache_reads + server_reads) / inputs if inputs else 0.0,
        "ranking": sorted(models.items(), key=lambda kv: (-kv[1], kv[0]))[:5],
        "runtime_ms": runtime if type(runtime) is int and runtime >= 0 else None,
        "antigravity_runtime_ms": pc.get("pcAntigravityRuntimeMs"),
        "pc_days": pc_days,
        "pc_first": min(pc_days),
        "server_days": server_days,
        "today": today,
    }


def tokens_on(usage, day):
    return usage["pc_days"].get(day, 0) + usage["server_days"].get(day, 0)


def last_30_days(usage):
    end = usage["today"]
    return [tokens_on(usage, end - timedelta(days=29 - i)) for i in range(30)]


def level(tokens, scale):
    if tokens <= 0:
        return 0
    return min(5, 1 + int(tokens / scale * 5))


def localize(username, theme, payload, usage):
    if theme == "claude":
        return _card(payload, usage)
    if theme == "odometer-claude":
        return _odometer(payload, usage)
    if theme == "grass-claude":
        return _grass(payload, usage)
    return payload


def _set_text(element, text):
    element[:] = []
    element.text = text


def _card(payload, usage):
    root = ET.fromstring(payload)
    card = root.find(tag("a"))
    texts = card.findall(tag("text"))

    def at(x, y=None):
        return [t for t in texts if t.get("x") == x and (y is None or t.get("y") == y)]

    total = usage["total"]
    _set_text(at("30", "132")[0], compact(total))
    copies = (total * 10 + BIBLE_TOKENS // 2) // BIBLE_TOKENS
    copies = f"{copies // 10}.{copies % 10}" if total < BIBLE_TOKENS * 10 else str((total + BIBLE_TOKENS // 2) // BIBLE_TOKENS)
    # Upstream turns "<book> <n>권 <verb>" into "Devouring <n> × <book>".
    _set_text(at("102", "62")[0], f"Bible {copies}권 냠냠")
    _set_text(at("515", "62")[0], f"{usage['cache_hit_rate']:.1%}")

    names, amounts, numbers = at("321"), at("520"), at("307")
    badges = card.findall(f"{tag('circle')}[@cx='307']")
    for index, row in enumerate(zip(names, amounts, badges, numbers)):
        if index >= len(usage["ranking"]):
            for element in row:
                element.set("display", "none")
            continue
        model, tokens = usage["ranking"][index]
        _set_text(row[0], model)
        if len(model) > 18:
            row[0].set("textLength", "137")
            row[0].set("lengthAdjust", "spacingAndGlyphs")
        _set_text(row[1], compact(tokens))

    daily = last_30_days(usage)
    scale = max(daily) or 1
    activity = card.find(f"{tag('g')}[@transform='translate(30, 164)']")
    for bar, tokens in zip(activity.findall(tag("rect")), daily, strict=True):
        height = max(2, round(30 * tokens / scale)) if tokens else 1
        bar.set("height", str(height))
        bar.set("y", str(30 - height))
        bar.set("fill", BAR_COLORS[level(tokens, scale)] if tokens else BAR_COLORS[1])

    summary = (f"Total tokens: {total:,}. PC and Docker server usage, excluding cache reads. "
               f"PC: {usage['pc_total']:,}. Server: {usage['server_total']:,}.")
    if usage["runtime_ms"] is not None:
        summary += f" Agent usage time: {usage['runtime_ms'] // MS_PER_HOUR:,}h on the PC."
    root.set("aria-label", summary)
    return ET.tostring(root, encoding="utf-8")


def _odometer(payload, usage):
    if usage["runtime_ms"] is None:
        return payload
    # server.runtime_hours() reads one digit per reel: g[@clip-path]/g/text[@y='40'].
    hours = str(usage["runtime_ms"] // MS_PER_HOUR)
    root = ET.Element(tag("svg"))
    reels = ET.SubElement(root, tag("g"), {"clip-path": "url(#reel)"})
    for digit in hours:
        ET.SubElement(ET.SubElement(reels, tag("g")), tag("text"), {"y": "40"}).text = digit
    return ET.tostring(root, encoding="utf-8")


def _grass(payload, usage):
    root = ET.fromstring(payload)
    card = root.find(tag("a"))
    cells = [c for c in card.iter(tag("rect")) if c.get("width") == "9" and c.get("height") == "9"]
    if not cells:
        return payload

    # Columns are weeks (x = 53 + 12·col), rows are Sunday..Saturday (y = 88 + 12·row).
    def position(cell):
        return round((float(cell.get("x")) - 53) / 12), round((float(cell.get("y")) - 88) / 12)

    last_col, last_row = position(cells[-1])
    today = usage["today"]
    candidates = [today, today - timedelta(days=1), today + timedelta(days=1)]
    last_day = next((d for d in candidates if (d.weekday() + 1) % 7 == last_row), today)

    scale = max(last_30_days(usage)) or 1
    for cell in cells:
        col, row = position(cell)
        day = last_day - timedelta(days=(last_col - col) * 7 + (last_row - row))
        ours = level(tokens_on(usage, day), scale)
        if day < usage["pc_first"]:
            # Older PC history is only in the API heatmap; keep whichever is busier.
            ours = max(ours, CELL_LEVELS.get((cell.get("fill") or "").lower(), 0))
        cell.set("fill", CELL_COLORS[ours])

    streak, day = 0, last_day
    if tokens_on(usage, day) == 0:
        day -= timedelta(days=1)
    while tokens_on(usage, day) > 0 and day >= usage["pc_first"]:
        streak += 1
        day -= timedelta(days=1)
    for text in card.iter(tag("text")):
        if re.fullmatch(r"\d+-day", text.text or ""):
            text.text = f"{streak}-day"

    _pixel_total(card, usage["year_total"])
    return ET.tostring(root, encoding="utf-8")


def _pixel_total(card, tokens):
    group = next((g for g in card.iter(tag("g")) if (g.get("aria-label") or "").endswith("tokens/year")), None)
    if group is None:
        return
    pixels = group.findall(tag("rect"))
    if not pixels:
        return
    fill = pixels[0].get("fill")
    x0 = min(float(p.get("x")) for p in pixels)
    y0 = min(float(p.get("y")) for p in pixels)
    for pixel in pixels:
        group.remove(pixel)
    x = x0
    for char in f"{tokens:,}":
        glyph = PIXEL_GLYPHS[char]
        for r, line in enumerate(glyph):
            for c, bit in enumerate(line):
                if bit == "#":
                    ET.SubElement(group, tag("rect"), {
                        "x": f"{x + c * PIXEL:.2f}", "y": f"{y0 + r * PIXEL:.2f}",
                        "width": "3.66", "height": "3.66", "fill": fill,
                    })
        x += (2.5 if char == "," else 4) * PIXEL
    group.set("aria-label", f"{tokens:,} tokens/year")
    for text in card.iter(tag("text")):
        if text.text == "tokens/year":
            text.set("x", f"{x + 7.65 - PIXEL:.2f}")
