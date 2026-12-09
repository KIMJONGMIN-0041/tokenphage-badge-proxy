from chiikawa import (
    CHARACTERS,
    HACHIWARE_MODE,
    MOMONGA_MODE,
    RAKKO_MODE,
    USAGI_MODE,
    WeeklyEffort,
    add_level_tag,
    add_stage_panel,
    analyze_weekly_from_claude,
    analyze_weekly_from_grass,
    build_chiikawa_grass_sprite,
    build_hachiware_grass_sprite,
    build_momonga_grass_sprite,
    build_rakko_grass_sprite,
    build_stage_svg_element,
    build_usagi_grass_sprite,
    load_local_hachiware_atlas,
    render_weekly_card,
    stage_info_for,
)
from pets import (
    CODEX_PET_EXAMPLE,
    DEFAULT_PET,
    GRASS_PHASE_MS,
    emotion_sequence,
    grass_animation,
    pet_atlas,
    pet_id,
    resolve_pet,
)

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import re
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

SVG = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")

BADGE_PATH = re.compile(r"/badge/([A-Za-z0-9][A-Za-z0-9-]{0,38})")
HEX_COLOR = re.compile(r"#[0-9a-fA-F]{6}")
PAINT_ATTRIBUTES = {"fill", "stroke", "stop-color", "flood-color"}
PALETTE = {
    "#0f172a": "#242426",  # Card background
    "#1e293b": "#424245",  # Dividers and empty activity cells
    "#94a3b8": "#afafb4",  # Secondary text
    "#4ade80": "#e0e0e3",  # Cache hit rate
}
BADGE_FONT = "'SF Mono',SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
PURPLE = "#D08BF5"
HACHIWARE_BLUE = "#68b8f0"
USAGI_GOLD = "#f5c842"
TOKEN_WHITE = "#ffffff"
ACTIVITY_GRAYS = {
    "#3a1e10": "#646464",
    "#6b3a1f": "#898989",
    "#a55733": "#adadad",
    "#d97757": "#d5d5d5",
    "#ffb38d": "#ffffff",
}
PURPLE_GRASS_LEVELS = {
    "#1c2536": "#35313b", "#5a2f1e": "#503454", "#8a3a1f": "#71477e",
    "#c05a30": "#955cab", "#e58a5f": "#b977d2", "#f6c9a8": PURPLE,
}
HACHIWARE_GRASS_LEVELS = {
    "#1c2536": "#31363d", "#5a2f1e": "#354d5e", "#8a3a1f": "#436b87",
    "#c05a30": "#538eb5", "#e58a5f": HACHIWARE_BLUE, "#f6c9a8": "#8fd6ff",
}
USAGI_GRASS_LEVELS = {
    "#1c2536": "#38352e", "#5a2f1e": "#5c4f2c", "#8a3a1f": "#856d2c",
    "#c05a30": "#b38f30", "#e58a5f": USAGI_GOLD, "#f6c9a8": "#ffe082",
}
SUPPORTED_THEMES = {
    "claude",
    "grass-claude",
    "chiikawa",
    "hachiware",
    "momonga",
    "usagi",
    "rakko",
    "rakko-claude",
    "rakko-grass",
}


def svg_tag(name):
    return f"{{{SVG}}}{name}"


def gray_color(value):
    if not HEX_COLOR.fullmatch(value):
        return value
    if value.lower() in PALETTE:
        return PALETTE[value.lower()]

    red, green, blue = (int(value[i:i + 2], 16) for i in (1, 3, 5))
    gray = round(0.2126 * red + 0.7152 * green + 0.0722 * blue)
    return "#" + f"{gray:02x}" * 3


def runtime_hours(odometer):
    root = ET.fromstring(odometer)
    # Each reel settles at zero translation, with its final digit at y=40.
    digits = root.findall(
        f".//{svg_tag('g')}[@clip-path]/{svg_tag('g')}/{svg_tag('text')}[@y='40']"
    )
    if not digits or any(not re.fullmatch(r"[0-9]", digit.text or "") for digit in digits):
        raise ValueError("Unexpected upstream odometer digits")
    return int("".join(digit.text for digit in digits))


def _normalize_pet(pet):
    """Accept either ('chiikawa'|'momonga'|'hachiware'|'rakko'|'hachiware-classic'|'codex', data) or legacy tuple."""
    if isinstance(pet, tuple) and len(pet) == 2 and (
        pet[0] in CHARACTERS or pet[0] in {"hachiware-classic", "codex"}
    ):
        return pet
    return ("codex", pet)


def _apply_stage_override(effort: WeeklyEffort, stage_override: int | None) -> WeeklyEffort:
    if stage_override is None:
        return effort
    stage = max(1, min(5, int(stage_override)))
    return WeeklyEffort(
        daily_levels=effort.daily_levels,
        active_days=effort.active_days,
        level_sum=effort.level_sum,
        peak_level=effort.peak_level,
        score=effort.score,
        stage=stage,
        momentum=effort.momentum,
        streak_days=effort.streak_days,
        pinned=True,
    )


def customize_svg(payload, pet, odometer, stage_override=None):
    pet_kind, pet_data = _normalize_pet(pet)
    effort = None
    if pet_kind in CHARACTERS or pet_kind == "hachiware-classic":
        effort = analyze_weekly_from_claude(payload)
        pinned = stage_override if stage_override is not None else (pet_data if pet_kind in CHARACTERS else None)
        effort = _apply_stage_override(effort, pinned)

    root = ET.fromstring(payload)
    if root.tag != svg_tag("svg") or root.get("viewBox") != "0 0 540 210":
        raise ValueError("Unexpected upstream Claude badge layout")

    card = root.find(svg_tag("a"))
    if card is None:
        raise ValueError("Unexpected upstream Claude badge content")
    mascot = card.find(f"{svg_tag('g')}[@shape-rendering='crispEdges']")
    original_colors = set(mascot.iter()) if mascot is not None else set()
    # Top 5 heading, ranks, names, and totals use the upstream column colors.
    original_colors.update(card.findall(f"{svg_tag('circle')}[@cx='307']"))
    original_colors.update(label for label in card.findall(svg_tag("text"))
                           if label.get("x") in {"300", "307", "321", "520"})
    activity = card.find(f"{svg_tag('g')}[@transform='translate(30, 164)']")
    activity_bars = set(activity.findall(svg_tag("rect"))) if activity is not None else set()
    for element in root.iter():
        if element in original_colors:
            continue
        for attribute in PAINT_ATTRIBUTES.intersection(element.attrib):
            color = element.attrib[attribute]
            if element in activity_bars and attribute == "fill":
                element.set(attribute, ACTIVITY_GRAYS.get(color.lower(), TOKEN_WHITE))
            else:
                element.set(attribute, gray_color(color))
        if element.get("attributeName") in PAINT_ATTRIBUTES:
            for attribute in ("values", "from", "to", "by"):
                if attribute in element.attrib:
                    element.set(attribute, ";".join(
                        gray_color(color.strip()) for color in element.attrib[attribute].split(";")
                    ))

    # The upstream template places the total and its unit on the same baseline.
    for label in card.findall(svg_tag("text")):
        if label.text == "TOKEN 누적":
            label.text = "Total tokens"
        elif label.text == "최근 30일":
            label.text = "Last 30 days"
        elif label.get("x") == "102" and label.get("y") == "62":
            book = re.fullmatch(r"(.+) ([0-9.,]+)권 .+", label.text or "")
            if book:
                label.text = f"Devouring {book[2]} × {book[1]}"
        if label.text in {"Total tokens", "tokens", "Last 30 days"}:
            label.set("fill", "#ffffff")
        elif label.get("x") == "30" and label.get("y") == "132":
            label.set("fill", TOKEN_WHITE)

    # Keep the original chart coordinates together in the right column.
    width = 720
    root.set("width", str(width))
    root.set("height", "242")
    root.set("viewBox", f"0 0 {width} 242")
    background = card.find(svg_tag("rect"))
    if background is not None:
        card.remove(background)
    stats = ET.Element(svg_tag("g"), {"transform": "translate(180 0)"})
    for element in list(card):
        if element is mascot or element.tag == svg_tag("defs"):
            continue
        card.remove(element)
        stats.append(element)
    for label in stats.findall(f"{svg_tag('text')}[@x='102']"):
        label.set("x", "30")
        if (label.text or "").startswith("@"):
            label.set("font-size", "22")
            label.set("y", "48" if effort is not None else "42")
        elif label.get("y") == "62" and effort is not None:
            label.set("y", "65")
        # Reserve the space starting at x=295 for the two usage statistics.
        font_size = int(label.get("font-size", "10"))
        if len(label.text or "") * font_size * 0.61 > 250:
            label.set("textLength", "250")
            label.set("lengthAdjust", "spacingAndGlyphs")
    if effort is not None:
        tag_char = pet_kind if pet_kind in CHARACTERS else "chiikawa"
        original_colors.update(add_level_tag(stats, effort, x=30, y=10, character=tag_char))
    for y, value, size, weight, color in (
        ("38", "🕒 AGENT USAGE TIME", "10", "500", "#afafb4"),
        ("62", f"{runtime_hours(odometer)}h", "22", "700", "#e0e0e3"),
    ):
        ET.SubElement(stats, svg_tag("text"), {
            "x": "385", "y": y, "text-anchor": "end",
            "font-size": size, "font-weight": weight, "fill": color,
        }).text = value
    card.append(stats)
    if mascot is not None:
        card.remove(mascot)
    card.insert(0, ET.Element(svg_tag("path"), {
        "d": "M0 0H182V210H12Q0 210 0 198Z", "fill": "#29292c",
    }))
    card.insert(1, ET.Element(svg_tag("path"), {
        "d": "M182.5 0V210", "stroke": "#414145",
    }))
    if pet_kind in CHARACTERS:
        original_colors.update(add_stage_panel(card, effort, character=pet_kind))
    else:
        add_pet(card, pet_data, 19, 27, 144, 156)
    if pet_kind == "hachiware":
        accent = HACHIWARE_BLUE
    elif pet_kind == "usagi":
        accent = USAGI_GOLD
    else:
        accent = PURPLE
    return finish_card(root, card, width, original_colors, accent_color=accent)


def customize_grass(payload, pet, stage_override=None):
    pet_kind, pet_data = _normalize_pet(pet)
    effort = None
    if pet_kind in CHARACTERS or pet_kind == "hachiware-classic":
        effort = analyze_weekly_from_grass(payload)
        pinned = stage_override if stage_override is not None else (pet_data if pet_kind in CHARACTERS else None)
        effort = _apply_stage_override(effort, pinned)

    root = ET.fromstring(payload)
    card = root.find(svg_tag("a"))
    if root.get("viewBox") != "0 0 700 190" or card is None:
        raise ValueError("Unexpected upstream grass badge layout")

    width = 700
    root.set("height", "222")
    root.set("viewBox", "0 0 700 222")
    if pet_kind == "hachiware":
        accent, levels = HACHIWARE_BLUE, HACHIWARE_GRASS_LEVELS
    elif pet_kind == "usagi":
        accent, levels = USAGI_GOLD, USAGI_GRASS_LEVELS
    else:
        accent, levels = PURPLE, PURPLE_GRASS_LEVELS
    for child in list(card):
        if child.tag == svg_tag("rect") and child.get("width") == "699":
            card.remove(child)
            continue
        if child.find(f"{svg_tag('g')}[@shape-rendering='crispEdges']") is not None and child.get("transform") is None:
            card.remove(child)
            continue  # Original mascot layer
        if child.get("width") == "9" and child.get("height") == "9":
            fill = child.get("fill")
            child.set("fill", levels.get(fill, fill))
        if child.get("aria-label", "").endswith("tokens/year"):
            for pixel in child.findall(svg_tag("rect")):
                pixel.set("fill", accent)
    scene = card.find(f"{svg_tag('g')}[@clip-path]")
    if scene is None:
        raise ValueError("Missing grass scenery")
    walker = ET.SubElement(scene, svg_tag("g"))
    travel_x = 205 if pet_kind == "chiikawa" else 265
    ET.SubElement(walker, svg_tag("animateTransform"), {
        "attributeName": "transform", "type": "translate",
        "values": f"0 0;0 0;{travel_x} 0;{travel_x} 0;0 0",
        "keyTimes": ";".join(f"{ms / GRASS_PHASE_MS[-1]:.8f}" for ms in GRASS_PHASE_MS),
        "dur": f"{GRASS_PHASE_MS[-1]}ms", "repeatCount": "indefinite",
    })
    original_colors = set()
    if pet_kind == "chiikawa":
        # Both Chiikawa (walking current stage) AND Hachiware (hachiware-svg) walk together!
        chiikawa_walker = build_chiikawa_grass_sprite(effort.stage, x=326, y=10, size=48)
        hachiware_walker = build_hachiware_grass_sprite(x=380, y=8, width=48, height=52)
        walker.append(chiikawa_walker)
        walker.append(hachiware_walker)
        original_colors.update(chiikawa_walker.iter())
        original_colors.update(hachiware_walker.iter())

        for label in card.findall(svg_tag("text")):
            if (label.text or "").startswith("@") and label.get("y") == "27":
                label.set("y", "32")
                break
        original_colors.update(add_level_tag(card, effort, x=68, y=4, character="chiikawa", compact=True))

        pill = ET.SubElement(card, svg_tag("g"), {"id": "chiikawa-grass-stage"})
        ET.SubElement(pill, svg_tag("rect"), {
            "x": "19", "y": "14", "width": "42", "height": "42", "rx": "10",
            "fill": "#2d2d33", "stroke": effort.info.accent, "stroke-width": "1.2",
        })
        mini = build_stage_svg_element(effort.stage, x=21, y=16, width=38, height=38, character="chiikawa")
        pill.append(mini)
        original_colors.update(pill.iter())
    elif pet_kind == "usagi":
        spec = CHARACTERS["usagi"]
        info = stage_info_for(effort.stage, "usagi")
        usagi_walker = build_usagi_grass_sprite(effort.stage, x=330, y=10, size=48)
        walker.append(usagi_walker)
        original_colors.update(usagi_walker.iter())

        for label in card.findall(svg_tag("text")):
            if (label.text or "").startswith("@") and label.get("y") == "27":
                label.set("y", "32")
                break
        original_colors.update(add_level_tag(card, effort, x=68, y=4, character="usagi", compact=True))

        pill = ET.SubElement(card, svg_tag("g"), {"id": spec.grass_id})
        ET.SubElement(pill, svg_tag("rect"), {
            "x": "19", "y": "14", "width": "42", "height": "42", "rx": "10",
            "fill": "#2d2d33", "stroke": info.accent, "stroke-width": "1.2",
        })
        mini = build_stage_svg_element(effort.stage, x=21, y=16, width=38, height=38, character="usagi")
        pill.append(mini)
        original_colors.update(pill.iter())
    elif pet_kind == "rakko":
        spec = CHARACTERS["rakko"]
        info = stage_info_for(effort.stage, "rakko")
        rakko_walker = build_rakko_grass_sprite(effort.stage, x=334, y=10, size=48)
        walker.append(rakko_walker)
        original_colors.update(rakko_walker.iter())

        for label in card.findall(svg_tag("text")):
            if (label.text or "").startswith("@") and label.get("y") == "27":
                label.set("y", "32")
                break
        original_colors.update(add_level_tag(card, effort, x=68, y=4, character="rakko", compact=True))

        pill = ET.SubElement(card, svg_tag("g"), {"id": spec.grass_id})
        ET.SubElement(pill, svg_tag("rect"), {
            "x": "19", "y": "14", "width": "42", "height": "42", "rx": "10",
            "fill": "#2d2d33", "stroke": info.accent, "stroke-width": "1.2",
        })
        mini = build_stage_svg_element(effort.stage, x=21, y=16, width=38, height=38, character="rakko")
        pill.append(mini)
        original_colors.update(pill.iter())
    elif pet_kind == "momonga":
        spec = CHARACTERS["momonga"]
        info = stage_info_for(effort.stage, "momonga")
        momonga_walker = build_momonga_grass_sprite(x=330, y=9, width=48, height=52)
        walker.append(momonga_walker)
        original_colors.update(momonga_walker.iter())

        for label in card.findall(svg_tag("text")):
            if (label.text or "").startswith("@") and label.get("y") == "27":
                label.set("y", "32")
                break
        original_colors.update(add_level_tag(card, effort, x=68, y=4, character="momonga", compact=True))

        pill = ET.SubElement(card, svg_tag("g"), {"id": spec.grass_id})
        ET.SubElement(pill, svg_tag("rect"), {
            "x": "19", "y": "14", "width": "42", "height": "42", "rx": "10",
            "fill": "#2d2d33", "stroke": info.accent, "stroke-width": "1.2",
        })
        mini = build_stage_svg_element(effort.stage, x=21, y=16, width=38, height=38, character="momonga")
        pill.append(mini)
        original_colors.update(pill.iter())
    elif pet_kind == "hachiware":
        spec = CHARACTERS[pet_kind]
        info = stage_info_for(effort.stage, pet_kind)
        char_walker = build_stage_svg_element(effort.stage, x=330, y=6, width=56, height=56, character=pet_kind)
        walker.append(char_walker)
        original_colors.update(char_walker.iter())

        for label in card.findall(svg_tag("text")):
            if (label.text or "").startswith("@") and label.get("y") == "27":
                label.set("y", "32")
                break
        original_colors.update(add_level_tag(card, effort, x=68, y=4, character=pet_kind, compact=True))

        pill = ET.SubElement(card, svg_tag("g"), {"id": spec.grass_id})
        ET.SubElement(pill, svg_tag("rect"), {
            "x": "19", "y": "14", "width": "42", "height": "42", "rx": "10",
            "fill": "#2d2d33", "stroke": info.accent, "stroke-width": "1.2",
        })
        mini = build_stage_svg_element(effort.stage, x=21, y=16, width=38, height=38, character=pet_kind)
        pill.append(mini)
        original_colors.update(pill.iter())
    elif pet_kind == "hachiware-classic":
        hachiware_walker = build_hachiware_grass_sprite(x=334, y=10, width=48, height=52)
        walker.append(hachiware_walker)
        original_colors.update(hachiware_walker.iter())
        for label in card.findall(svg_tag("text")):
            if (label.text or "").startswith("@") and label.get("y") == "27":
                label.set("y", "32")
                break
        original_colors.update(add_level_tag(card, effort, x=68, y=4, character="chiikawa", compact=True))
    else:
        add_pet(walker, pet_data, 334, 12, 48, 52, grass_animation())
    return finish_card(root, card, width, original_colors, accent_color=accent)


def add_pet(parent, pet, x, y, width, height, animation=None):
    name, image_uri, atlas_height = pet
    portrait = ET.SubElement(parent, svg_tag("svg"), {
        "x": str(x), "y": str(y), "width": str(width), "height": str(height),
        "viewBox": "0 0 192 208", "overflow": "hidden",
    })
    ET.SubElement(portrait, svg_tag("title")).text = name
    image = ET.SubElement(portrait, svg_tag("image"), {
        "width": "1536", "height": str(atlas_height),
        "{http://www.w3.org/1999/xlink}href": image_uri,
    })
    if animation is None:
        frames = emotion_sequence()
        animation = {"values": ";".join(frames), "dur": f"{len(frames) * 0.28:.2f}s"}
    ET.SubElement(image, svg_tag("animateTransform"), {
        "attributeName": "transform", "type": "translate", "calcMode": "discrete",
        "repeatCount": "indefinite", **animation,
    })


def finish_card(root, card, width, original_colors, accent_color=PURPLE):
    card.set("transform", "translate(0 32)")
    root.insert(0, ET.Element(svg_tag("rect"), {
        "width": str(width), "height": root.get("height"), "rx": "12", "fill": "#242426",
    }))
    header = ET.SubElement(root, svg_tag("g"), {"aria-hidden": "true"})
    ET.SubElement(header, svg_tag("path"), {
        "d": f"M0 32V12A12 12 0 0 1 12 0H{width - 12}A12 12 0 0 1 {width} 12V32Z",
        "fill": "#343437",
    })
    ET.SubElement(header, svg_tag("path"), {
        "d": f"M0 31.5H{width}", "stroke": "#4c4c50",
    })
    for x, color in ((18, "#ff5f57"), (34, "#febc2e"), (50, "#28c840")):
        ET.SubElement(header, svg_tag("circle"), {
            "cx": str(x), "cy": "16", "r": "5", "fill": color,
        })
    title = ET.SubElement(header, svg_tag("text"), {
        "x": str(width // 2), "y": "20", "text-anchor": "middle", "fill": "#d5d5d8",
        "font-size": "12", "font-weight": "600",
    })
    title.text = "TokenPhage"
    for label in root.iter(svg_tag("text")):
        label.set("font-family", BADGE_FONT)
        if label in original_colors:
            continue
        parts = re.split(r"(@|[0-9]+(?:[.,][0-9]+)*)", label.text or "")
        label.text = parts[0]
        for accent, rest in zip(parts[1::2], parts[2::2]):
            span = ET.SubElement(label, svg_tag("tspan"), {"fill": accent_color})
            span.text = accent
            span.tail = rest
    return ET.tostring(root, encoding="utf-8")


def fetch_badge(username, theme):
    upstream = f"https://api.tokenphage.com/badge/{username}?theme={theme}&mode=dark"
    request = Request(upstream, headers={
        "Accept": "image/svg+xml",
        "User-Agent": "TokenPhageBadgeProxy/1.0",
    })
    with urlopen(request, timeout=10) as response:
        return response.read()


def render_badge(username, pet, theme="claude", stage_override=None):
    if theme in CHARACTERS:
        payload = fetch_badge(username, "grass-claude")
        effort = analyze_weekly_from_grass(payload)
        pet_kind, pet_data = _normalize_pet(pet)
        pinned = stage_override if stage_override is not None else (pet_data if pet_kind == theme else None)
        effort = _apply_stage_override(effort, pinned)
        return render_weekly_card(username, effort, BADGE_FONT, character=theme)
    if theme == "rakko-claude":
        pet_kind, pet_data = _normalize_pet(pet)
        pinned = stage_override if stage_override is not None else (pet_data if pet_kind == "rakko" else None)
        return customize_svg(
            fetch_badge(username, "claude"),
            ("rakko", pinned),
            fetch_badge(username, "odometer-claude"),
            stage_override=stage_override,
        )
    if theme == "rakko-grass":
        pet_kind, pet_data = _normalize_pet(pet)
        pinned = stage_override if stage_override is not None else (pet_data if pet_kind == "rakko" else None)
        return customize_grass(
            fetch_badge(username, "grass-claude"),
            ("rakko", pinned),
            stage_override=stage_override,
        )
    payload = fetch_badge(username, theme)
    if theme == "grass-claude":
        return customize_grass(payload, pet, stage_override=stage_override)
    return customize_svg(payload, pet, fetch_badge(username, "odometer-claude"), stage_override=stage_override)


def _parse_stage_param(raw):
    if not raw:
        return None
    if not re.fullmatch(r"[1-5]", raw.strip()):
        raise ValueError("Expected stage 1..5")
    return int(raw.strip())


class BadgeHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/":
            page = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Choose a badge character</title>
<style>body{{max-width:44rem;margin:10vh auto;padding:1rem;background:#242426;color:#eee;font:16px system-ui}}label,input,select{{display:block}}input,select,button{{box-sizing:border-box;padding:.7rem;font:inherit;border-radius:.5rem}}input,select{{width:100%;margin:.4rem 0 1rem;background:#2f2f34;color:#eee;border:1px solid #45454d}}button{{cursor:pointer;background:#D08BF5;color:#1a1520;border:none;font-weight:700}}small{{color:#afafb4;display:block;margin:-.6rem 0 1rem}}</style>
<h1>Choose a badge character</h1><form id="picker">
<label>Character mode or Codex Pets URL<input name="pet" required value="{DEFAULT_PET}"></label>
<small>Use <code>chiikawa-stages</code>, <code>{MOMONGA_MODE}</code>, <code>{HACHIWARE_MODE}</code>, <code>{USAGI_MODE}</code>, or <code>{RAKKO_MODE}</code> (auto D-7..D-1 LV.1-5), <code>chiikawa-1</code>..<code>5</code>, <code>momonga-1</code>..<code>5</code>, <code>hachiware-1</code>..<code>5</code>, <code>usagi-1</code>..<code>5</code>, <code>rakko-1</code>..<code>5</code>, or a Codex Pets URL like <code>{CODEX_PET_EXAMPLE}</code>.</small>
<label>TokenPhage username<input name="username" required placeholder="Your GitHub username"></label>
<label>Theme <select name="theme"><option value="claude">claude (Usage card · Chiikawa / Momonga / Hachiware / Usagi / Rakko)</option><option value="rakko-claude">rakko-claude (Usage card · Rakko LV.1-5)</option><option value="chiikawa">chiikawa (7-Day Chiikawa report)</option><option value="momonga">momonga (7-Day Momonga report)</option><option value="hachiware">hachiware (7-Day Hachiware report)</option><option value="usagi">usagi (7-Day Usagi report)</option><option value="rakko">rakko (7-Day Rakko report)</option><option value="grass-claude">grass-claude (Annual heatmap)</option><option value="rakko-grass">rakko-grass (Annual heatmap · Rakko LV.1-5)</option></select></label>
<label>Force character stage (optional)<select name="stage"><option value="">Auto (D-7 ~ D-1)</option><option value="1">LV.1 · RESTING</option><option value="2">LV.2 · WARMING UP</option><option value="3">LV.3 · FOCUSED</option><option value="4">LV.4 · OVERDRIVE</option><option value="5">LV.5 · AWAKENED</option></select></label>
<button>Open badge</button></form>
<script>document.querySelector('form').onsubmit = event => {{
  event.preventDefault();
  const data = new FormData(event.target);
  const params = new URLSearchParams({{pet: data.get('pet').trim(), theme: data.get('theme')}});
  if (data.get('stage')) params.set('stage', data.get('stage'));
  location.href = '/badge/' + encodeURIComponent(data.get('username').trim()) + '?' + params;
}};</script></html>""".encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(page)))
            self.end_headers()
            self.wfile.write(page)
            return
        match = BADGE_PATH.fullmatch(url.path)
        if not match:
            self.send_error(404)
            return
        query = parse_qs(url.query)
        theme = query.get("theme", ["claude"])[0]
        if theme not in SUPPORTED_THEMES:
            self.send_error(
                400,
                "Supported themes: claude, hachiware, grass-claude, chiikawa, momonga, usagi, rakko, rakko-claude, rakko-grass",
            )
            return

        try:
            stage_override = _parse_stage_param(query.get("stage", [""])[0])
        except ValueError:
            self.send_error(400, "Expected stage between 1 and 5")
            return

        pet_spec = query.get("pet", [DEFAULT_PET])[0]
        try:
            pet = resolve_pet(pet_spec)
        except ValueError:
            self.send_error(
                400,
                "Expected chiikawa-stages, momonga-stages, hachiware-stages, usagi-stages, rakko-stages, or a Codex Pets page URL",
            )
            return
        except HTTPError as error:
            self.send_error(404 if error.code == 404 else 502, "Could not load Codex pet")
            return
        except (OSError, KeyError, TypeError):
            self.send_error(502, "Could not load Codex pet")
            return

        username = match.group(1)
        try:
            svg = render_badge(username, pet, theme, stage_override=stage_override)
        except HTTPError as error:
            if error.code == 404:
                self.send_error(404, "TokenPhage user not found")
            else:
                self.send_error(502, "TokenPhage unavailable")
            return
        except (URLError, TimeoutError, ET.ParseError, ValueError):
            self.send_error(502, "Could not render the TokenPhage badge")
            return

        self.send_response(200)
        self.send_header("Content-Type", "image/svg+xml; charset=utf-8")
        self.send_header("Cache-Control", "public, max-age=300")
        self.send_header("Content-Length", str(len(svg)))
        self.end_headers()
        self.wfile.write(svg)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Serve a graphite TokenPhage badge.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8787)
    args = parser.parse_args()
    with ThreadingHTTPServer((args.host, args.port), BadgeHandler) as server:
        print(f"Listening at http://{args.host}:{args.port}", flush=True)
        server.serve_forever()
