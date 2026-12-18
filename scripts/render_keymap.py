#!/usr/bin/env python3
"""Generate SVG keymap sheets and standalone interactive HTML from p31n.keymap."""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEYMAP_PATH = ROOT / "boards/shields/p31n/p31n.keymap"
MACROS_PATH = ROOT / "boards/shields/p31n/p31n-macros.dtsi"
DOCS_DIR = ROOT / "docs"

LAYER_META = {
    "default_layer": {
        "short": "L0 默认",
        "title": "Layer 0 · 默认层（default_layer）",
        "hint": "点底排层键可跳转对应层",
    },
    "fn1_layer": {
        "short": "L1 编辑右",
        "title": "Layer 1 · 右手编辑与括号（fn1_layer）",
        "hint": "顶/底排 Bksp/Enter/Del，中排 [ ] \\，N 位空格",
    },
    "fn2_layer": {
        "short": "L2 编辑左",
        "title": "Layer 2 · 左手编辑与符号（fn2_layer）",
        "hint": "顶/底排 Esc/`/Tab，中排 ' - =，B 位空格",
    },
    "fn3_layer": {
        "short": "L3 数字",
        "title": "Layer 3 · 数字小键盘（fn3_layer）",
        "hint": "右手 3×3 数字小键盘 + 四则运算",
    },
    "fn4_layer": {
        "short": "L4 功能键",
        "title": "Layer 4 · 功能键 F1–F24（fn4_layer）",
        "hint": "HKRO 保证 F13–F24 可用",
    },
    "fn5_layer": {
        "short": "L5 媒体/宏",
        "title": "Layer 5 · 媒体、亮度与宏（fn5_layer）",
        "hint": "m1–m5 公开版为占位文本，个人版由私有宏覆盖",
    },
    "fn6_layer": {
        "short": "L6 鼠标",
        "title": "Layer 6 · 鼠标与滚轮（fn6_layer）",
        "hint": "左手 B/V/C/G/F 对应左/右/中/4/5 · 右手光标与四向滚轮",
    },
    "fn7_layer": {
        "short": "L7 方向",
        "title": "Layer 7 · 方向与导航（fn7_layer）",
        "hint": "左手十字方向 + 翻页 / 右手修饰键",
    },
    "fn8_layer": {
        "short": "L8 系统",
        "title": "Layer 8 · 系统与蓝牙（fn8_layer）",
        "hint": "按住中键再按 O 进入 Bootloader",
    },
}

KEY_LABELS = {
    "LALT": "⌥",
    "RALT": "⌥",
    "LGUI": "⌘",
    "RGUI": "⌘",
    "LSHFT": "⇧",
    "RSHFT": "⇧",
    "LCTRL": "⌃",
    "RCTRL": "⌃",
    "SEMI": ";",
    "COMMA": ",",
    "DOT": ".",
    "SLASH": "/",
    "SQT": "'",
    "GRAVE": "`",
    "MINUS": "-",
    "EQUAL": "=",
    "LBKT": "[",
    "RBKT": "]",
    "BSLH": "\\",
    "SPACE": "Space",
    "BSPC": "Bksp",
    "ENTER": "Enter",
    "DEL": "Del",
    "ESC": "Esc",
    "TAB": "Tab",
    "UP": "↑",
    "DOWN": "↓",
    "LEFT": "←",
    "RIGHT": "→",
    "HOME": "Home",
    "END": "End",
    "PG_UP": "PgUp",
    "PG_DN": "PgDn",
    "KP_PLUS": "KP+",
    "KP_MINUS": "KP-",
    "KP_ASTERISK": "KP*",
    "KP_SLASH": "KP/",
    "KP_DOT": "KP.",
    "C_REWIND": "快退",
    "C_PP": "播/停",
    "C_FF": "快进",
    "C_BRI_DN": "亮-",
    "C_BRI_UP": "亮+",
    "PSCRN": "PrtSc",
    "C_VOL_DN": "音-",
    "C_VOL_UP": "音+",
    "C_MUTE": "静音",
}

MOD_WRAP = {
    "LC": ("L", "⌃"),
    "RC": ("R", "⌃"),
    "LA": ("L", "⌥"),
    "RA": ("R", "⌥"),
    "LG": ("L", "⌘"),
    "RG": ("R", "⌘"),
    "LS": ("L", "⇧"),
    "RS": ("R", "⇧"),
}

MOD_BASE = {
    "LALT": ("L", "⌥"),
    "RALT": ("R", "⌥"),
    "LGUI": ("L", "⌘"),
    "RGUI": ("R", "⌘"),
    "LSHFT": ("L", "⇧"),
    "RSHFT": ("R", "⇧"),
    "LCTRL": ("L", "⌃"),
    "RCTRL": ("R", "⌃"),
}

MACRO_INFO = {
    "quote_pair": ("\"\" 光标中置", "\"\"", "&quote_pair → LS(SQT) LS(SQT) LEFT"),
    "m6": ("( ) 光标中置", "()", "&m6 → LS(N9) LS(N0) LEFT"),
    "m10": ("宏 m10", "m10", "&m10（公开版：⌘Space → ⌘4）"),
    "screenshot_region": ("区域截图", "区域截", "&screenshot_region → ⌘⇧4"),
    "screenshot_window": ("窗口截图", "窗口截", "&screenshot_window → ⌘⇧4 + Space"),
    "screenshot_toolbar": ("截屏工具栏", "截屏栏", "&screenshot_toolbar → ⌘⇧5"),
    "screenshot_full": ("全屏截图", "全屏截", "&screenshot_full → ⌘⇧3"),
    "screenshot_touchbar": ("触控栏截图", "触控截", "&screenshot_touchbar → ⌘⇧6"),
}

COMBO_FRIENDLY = {
    "LC(UP)": ("调度中心", "调度"),
    "LG(SPACE)": ("⌘ Space", "⌘Spc"),
    "LC(SPACE)": ("⌃ Space", "⌃Spc"),
    "LG(SEMI)": ("⌘ ;", "⌘;"),
    "SPACE": ("Space", "Space"),
}

MOUSE_MOVE = {
    "MOVE_UP": "鼠↑",
    "MOVE_DOWN": "鼠↓",
    "MOVE_LEFT": "鼠←",
    "MOVE_RIGHT": "鼠→",
}

MOUSE_SCROLL = {
    "SCRL_UP": "滚轮↑",
    "SCRL_DOWN": "滚轮↓",
    "SCRL_LEFT": "滚轮←",
    "SCRL_RIGHT": "滚轮→",
}

MOUSE_BTN = {
    "LCLK": "左键",
    "RCLK": "右键",
    "MCLK": "中键",
    "MB4": "MB4",
    "MB5": "MB5",
}


def strip_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"//.*", "", text)
    return text


def format_keycode(expr: str) -> str:
    expr = expr.strip()
    if expr in KEY_LABELS:
        return KEY_LABELS[expr]
    if re.fullmatch(r"N[0-9]", expr):
        return expr[1:]

    mods: list[tuple[str, str]] = []
    cur = expr
    while True:
        m = re.fullmatch(r"([LR][CAGS])\((.+)\)", cur)
        if not m:
            break
        mods.append(MOD_WRAP[m.group(1)])
        cur = m.group(2).strip()

    if mods:
        if cur in MOD_BASE:
            mods.append(MOD_BASE[cur])
            return "".join(sym for _, sym in mods)
        base = format_keycode(cur)
        return "".join(sym for _, sym in mods) + base

    return expr


def parse_binding(raw: str, macros: dict[str, str], layer_names: list[str]) -> dict:
    code = " ".join(raw.split())
    parts = code.split()
    beh = parts[0]

    if beh in ("&none", "&trans"):
        return {"tap": "" if beh == "&none" else "▽", "sub": "", "kind": "none", "code": code}

    if beh == "&kp":
        kc = parts[1]
        label = format_keycode(kc)
        is_mod = kc in MOD_BASE or bool(re.fullmatch(r"[LR][CAGS]\([LR](?:ALT|GUI|SHFT|CTRL)\)", kc))
        return {"tap": label, "sub": "", "kind": "mod" if is_mod else "act", "code": code}

    if beh == "&mt":
        mod, tap = parts[1], parts[2]
        return {
            "tap": format_keycode(tap),
            "sub": format_keycode(mod),
            "kind": "mod",
            "code": code,
        }

    if beh == "&lt":
        layer_idx = int(parts[1])
        tap = parts[2]
        return {
            "tap": format_keycode(tap),
            "sub": f"L{layer_idx}",
            "kind": "layer",
            "jump": f"L{layer_idx}",
            "layerTarget": layer_idx,
            "code": code,
        }

    if beh == "&mo":
        layer_idx = int(parts[1])
        short = "系统"
        if layer_idx < len(layer_names):
            meta = LAYER_META.get(layer_names[layer_idx], {})
            short = meta.get("short", f"L{layer_idx}").split()[-1]
        return {
            "tap": f"mo L{layer_idx}",
            "sub": short,
            "kind": "layer",
            "jump": f"L{layer_idx}",
            "layerTarget": layer_idx,
            "code": code,
        }

    if beh == "&tog":
        layer_idx = int(parts[1])
        return {"tap": f"tog {layer_idx}", "sub": "锁定", "kind": "layer", "code": code}

    if beh == "&mmv":
        return {"tap": MOUSE_MOVE.get(parts[1], parts[1]), "sub": "", "kind": "act", "code": code}

    if beh == "&msc":
        return {"tap": MOUSE_SCROLL.get(parts[1], parts[1]), "sub": "", "kind": "act", "code": code}

    if beh == "&mkp":
        return {"tap": MOUSE_BTN.get(parts[1], parts[1]), "sub": "", "kind": "act", "code": code}

    if beh == "&bt":
        if parts[1] == "BT_SEL":
            return {"tap": f"BT {parts[2]}", "sub": "", "kind": "sys", "code": code}
        if parts[1] == "BT_CLR":
            return {"tap": "BT清", "sub": "", "kind": "sys", "code": code}
        return {"tap": parts[1], "sub": "", "kind": "sys", "code": code}

    if beh == "&out":
        label = "BLE" if parts[1] == "OUT_BLE" else ("USB" if parts[1] == "OUT_USB" else parts[1])
        return {"tap": label, "sub": "", "kind": "sys", "code": code}

    if beh == "&bootloader":
        return {"tap": "Boot", "sub": "", "kind": "sys", "code": code}

    name = beh.lstrip("&")
    if re.fullmatch(r"m[1-5]", name):
        n = name[1:]
        return {
            "tap": name,
            "sub": "",
            "kind": "macro",
            "code": f"&{name}（公开版：PLACEHOLDER{n}，个人版由私有宏覆盖）",
        }
    if name in MACRO_INFO:
        label, short, desc = MACRO_INFO[name]
        return {"tap": short, "sub": "", "kind": "macro", "code": desc, "label": label}

    return {"tap": name, "sub": "", "kind": "macro" if name in macros else "act", "code": code}


def extract_brace_block(text: str, start_pattern: str) -> str:
    m = re.search(start_pattern, text, re.S)
    if not m:
        return ""
    brace_start = text.find("{", m.start())
    if brace_start < 0:
        return ""
    depth = 0
    for i in range(brace_start, len(text)):
        ch = text[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[brace_start + 1 : i]
    return ""


def parse_keymap() -> dict:
    raw_keymap = KEYMAP_PATH.read_text(encoding="utf-8")
    raw_macros = MACROS_PATH.read_text(encoding="utf-8")
    keymap_text = strip_comments(raw_keymap)
    macros_text = strip_comments(raw_macros)

    move_val_m = re.search(r"#define\s+ZMK_POINTING_DEFAULT_MOVE_VAL\s+(\d+)", raw_keymap)
    move_val = int(move_val_m.group(1)) if move_val_m else 1200

    lt_term_m = re.search(r"&lt\s*\{[^}]*tapping-term-ms\s*=\s*<(\d+)>", keymap_text, re.S)
    mt_term_m = re.search(r"&mt\s*\{[^}]*tapping-term-ms\s*=\s*<(\d+)>", keymap_text, re.S)
    tapping_term = int((lt_term_m or mt_term_m).group(1)) if (lt_term_m or mt_term_m) else 175

    macros: dict[str, str] = {}
    for src in (macros_text, keymap_text):
        for m in re.finditer(
            r"(\w+)\s*:\s*\1\s*\{[^}]*compatible\s*=\s*\"zmk,behavior-macro\"[^}]*bindings\s*=\s*<([^>]+)>",
            src,
            re.S,
        ):
            macros[m.group(1)] = " ".join(m.group(2).split())

    raw_layers: list[tuple[str, list[str]]] = []
    for m in re.finditer(r"(\w+_layer)\s*\{\s*bindings\s*=\s*<([^>]+)>;", keymap_text, re.S):
        name = m.group(1)
        items = [b.strip() for b in re.split(r"(?=&)", m.group(2)) if b.strip()]
        if len(items) != 31:
            raise ValueError(f"{name} expected 31 bindings, got {len(items)}")
        raw_layers.append((name, items))

    layer_names = [name for name, _ in raw_layers]
    parsed_layers = []
    triggers_by_layer: dict[int, list[int]] = {i: [] for i in range(len(raw_layers))}

    for idx, (name, items) in enumerate(raw_layers):
        keys = [parse_binding(item, macros, layer_names) for item in items]
        if idx == 0:
            for k_idx, k in enumerate(keys):
                if "layerTarget" in k:
                    triggers_by_layer[k["layerTarget"]].append(k_idx)
        parsed_layers.append((name, keys))

    base_labels = [k["tap"] if i != 25 else "中" for i, k in enumerate(parsed_layers[0][1])]

    layers = []
    for idx, (name, keys) in enumerate(parsed_layers):
        meta = LAYER_META.get(
            name,
            {
                "short": f"L{idx}",
                "title": f"Layer {idx} · {name}",
                "hint": "",
            },
        )
        trigs = triggers_by_layer.get(idx, [])
        if idx == 0:
            trigger_desc = "主字母层 · 顶排与 C/, 长按修饰，其余底排长按切层"
        else:
            trig_names = " 或 ".join("中键 1.5u" if t == 25 else base_labels[t] for t in trigs) or "无直接触发键"
            has_tog = keys[25]["code"].startswith("&tog ")
            trigger_desc = f"按住 {trig_names} 进入" + (f" · 中键 tog {idx} 锁定/解锁" if has_tog else "")

        hint = meta["hint"]
        if name == "fn6_layer":
            hint = f"光标速度 {move_val} · " + hint

        layers.append(
            {
                "id": f"L{idx}",
                "index": idx,
                "name": name,
                "short": meta["short"],
                "title": meta["title"],
                "trigger": trigger_desc,
                "hint": hint,
                "triggers": trigs,
                "keys": [{k: v for k, v in item.items() if k != "layerTarget"} for item in keys],
            }
        )

    combos = []
    combo_timeout = 50
    combos_body = extract_brace_block(keymap_text, r"\bcombos\s*\{")
    if combos_body:
        for m in re.finditer(
            r"(\w+)\s*\{\s*timeout-ms\s*=\s*<(\d+)>;\s*key-positions\s*=\s*<(\d+)\s+(\d+)>;\s*bindings\s*=\s*<([^>]+)>;\s*layers\s*=\s*<([^>]+)>;\s*\};",
            combos_body,
            re.S,
        ):
            c_id, timeout, p1, p2, bind_raw, layers_raw = m.groups()
            combo_timeout = int(timeout)
            k1, k2 = int(p1), int(p2)
            bind = " ".join(bind_raw.split())
            pair = f"{base_labels[k1]} + {base_labels[k2]}"
            if bind.startswith("&kp "):
                kc = bind.split()[1]
                if kc in COMBO_FRIENDLY:
                    label, short = COMBO_FRIENDLY[kc]
                else:
                    label = format_keycode(kc)
                    short = label
                code = bind
            else:
                bname = bind.lstrip("&")
                if bname in MACRO_INFO:
                    label, short, code = MACRO_INFO[bname]
                else:
                    label, short, code = bname, bname, bind
            combos.append(
                {
                    "id": c_id,
                    "keys": [k1, k2],
                    "pair": pair,
                    "short": short,
                    "label": label,
                    "code": code,
                    "layers": [int(x) for x in layers_raw.split()],
                }
            )

    # Order combos cleanly: Space first, then top row inward-outward, then home row inward-outward
    def combo_sort_key(c: dict) -> tuple[int, int]:
        k1 = c["keys"][0]
        if k1 >= 20:
            return (0, k1)
        if k1 < 10:
            return (1, -k1)
        return (2, -k1)

    combos.sort(key=combo_sort_key)

    return {
        "tappingTermMs": tapping_term,
        "comboTimeoutMs": combo_timeout,
        "moveVal": move_val,
        "baseLabels": base_labels,
        "layers": layers,
        "combos": combos,
    }


THEMES = {
    "light": {
        "canvas": "#ffffff",
        "border": "#d0d7de",
        "divider": "#e5e9ef",
        "fg": "#1f2328",
        "muted": "#59636e",
        "key_bg": "#f6f8fa",
        "key_border": "#d0d7de",
        "none_bg": "#fafbfc",
        "none_border": "#e5e9ef",
        "none_fg": "#9aa3ad",
        "layer_bg": "#ddf4ff",
        "layer_border": "#54aeff",
        "layer_sub": "#0969da",
        "sys_bg": "#fff8c5",
        "sys_border": "#d4a72c",
        "macro_bg": "#fbefff",
        "macro_border": "#c297ff",
        "trig_border": "#0969da",
        "trig_bg": "#eef6ff",
        "pill_bg": "#f6f8fa",
        "pill_pair_bg": "#dafbe1",
        "pill_pair_fg": "#1a7f37",
    },
    "dark": {
        "canvas": "#0d1117",
        "border": "#30363d",
        "divider": "#21262d",
        "fg": "#e6edf3",
        "muted": "#8b949e",
        "key_bg": "#161b22",
        "key_border": "#30363d",
        "none_bg": "#0d1117",
        "none_border": "#21262d",
        "none_fg": "#484f58",
        "layer_bg": "#12263f",
        "layer_border": "#388bfd",
        "layer_sub": "#58a6ff",
        "sys_bg": "#2b2210",
        "sys_border": "#9e6a03",
        "macro_bg": "#261a36",
        "macro_border": "#8957e5",
        "trig_border": "#58a6ff",
        "trig_bg": "#132238",
        "pill_bg": "#161b22",
        "pill_pair_bg": "#122d1f",
        "pill_pair_fg": "#3fb950",
    },
}

FONT_SANS = '-apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif'
FONT_MONO = 'ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace'


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def render_board_svg(
    layer: dict,
    base_labels: list[str],
    theme: dict,
    x0: int,
    y0: int,
    key_h: int,
) -> list[str]:
    key_w = 64
    center_w = 96
    gap = 6
    out: list[str] = []

    def col_x(col: int) -> tuple[int, int]:
        if col < 5:
            return x0 + col * (key_w + gap), key_w
        if col == 5:
            return x0 + 5 * (key_w + gap), center_w
        return x0 + 5 * (key_w + gap) + center_w + gap + (col - 6) * (key_w + gap), key_w

    slots = [
        (0, [0, 1, 2, 3, 4, None, 5, 6, 7, 8, 9]),
        (1, [10, 11, 12, 13, 14, None, 15, 16, 17, 18, 19]),
        (2, [20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30]),
    ]

    is_base = layer["index"] == 0
    trigs = set(layer["triggers"])

    for row_i, row_slots in slots:
        ry = y0 + row_i * (key_h + gap)
        for col_i, k_idx in enumerate(row_slots):
            if k_idx is None:
                continue
            kx, kw = col_x(col_i)
            key = layer["keys"][k_idx]
            kind = key["kind"]
            is_trig = (not is_base) and (k_idx in trigs)

            stroke_dash = ""
            if kind == "none":
                bg = theme["trig_bg"] if is_trig else theme["none_bg"]
                bd = theme["trig_border"] if is_trig else theme["none_border"]
                fg = theme["layer_sub"] if is_trig else theme["none_fg"]
                if is_trig:
                    stroke_dash = ' stroke-dasharray="4 3"'
            elif kind == "layer":
                bg = theme["layer_bg"]
                bd = theme["layer_border"]
                fg = theme["fg"]
            elif kind == "sys":
                bg = theme["sys_bg"]
                bd = theme["sys_border"]
                fg = theme["fg"]
            elif kind == "macro":
                bg = theme["macro_bg"]
                bd = theme["macro_border"]
                fg = theme["fg"]
            else:
                bg = theme["trig_bg"] if is_trig else theme["key_bg"]
                bd = theme["trig_border"] if is_trig else theme["key_border"]
                fg = theme["fg"]

            out.append(
                f'  <rect x="{kx}" y="{ry}" width="{kw}" height="{key_h}" rx="8" '
                f'fill="{bg}" stroke="{bd}" stroke-width="1.2"{stroke_dash} />'
            )

            tap = key["tap"]
            if is_base:
                sub = key["sub"]
            elif is_trig and kind == "none":
                tap = "按住"
                sub = ""
            elif is_trig:
                sub = "按住"
            else:
                sub = key["sub"]

            cx = kx + kw / 2
            tap_size = 12 if len(tap) >= 5 else (13 if len(tap) >= 4 else 14)

            if sub:
                tap_y = ry + key_h * 0.44
                sub_y = ry + key_h * 0.79
                sub_fill = theme["layer_sub"] if (is_base and kind == "layer") or is_trig else theme["muted"]
                sub_weight = "600" if (is_base and kind == "layer") or is_trig else "400"
                out.append(
                    f'  <text x="{cx:.1f}" y="{tap_y:.1f}" text-anchor="middle" dominant-baseline="middle" '
                    f'font-size="{tap_size}" font-weight="600" fill="{fg}">{esc(tap)}</text>'
                )
                out.append(
                    f'  <text x="{cx:.1f}" y="{sub_y:.1f}" text-anchor="middle" dominant-baseline="middle" '
                    f'font-size="11" font-weight="{sub_weight}" fill="{sub_fill}">{esc(sub)}</text>'
                )
            elif tap:
                out.append(
                    f'  <text x="{cx:.1f}" y="{ry + key_h / 2:.1f}" text-anchor="middle" dominant-baseline="middle" '
                    f'font-size="{tap_size}" font-weight="600" fill="{fg}">{esc(tap)}</text>'
                )

    return out


def render_overview_svg(data: dict, theme_name: str) -> str:
    t = THEMES[theme_name]
    width = 860
    pad_x = 32
    key_h = 54
    board_y = 60
    board_h = 3 * key_h + 2 * 6  # 174
    divider_y = board_y + board_h + 22
    combo_header_y = divider_y + 26
    pills_y = combo_header_y + 18

    combos = data["combos"]
    cols = 4
    pill_gap = 8
    pill_w = (width - 2 * pad_x - (cols - 1) * pill_gap) / cols
    pill_h = 30
    rows = (len(combos) + cols - 1) // cols
    height = int(pills_y + rows * (pill_h + pill_gap) - pill_gap + 24)

    l0 = data["layers"][0]
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f'  <style>text {{ font-family: {FONT_SANS}; }} .mono {{ font-family: {FONT_MONO}; }}</style>',
        f'  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="12" fill="{t["canvas"]}" stroke="{t["border"]}" />',
        f'  <text x="{pad_x}" y="30" font-size="15" font-weight="700" fill="{t["fg"]}">{esc(l0["title"])}</text>',
        f'  <text x="{pad_x}" y="48" font-size="12" fill="{t["muted"]}">{esc(l0["trigger"])}</text>',
        f'  <text x="{width - pad_x}" y="30" text-anchor="end" font-size="12" class="mono" fill="{t["muted"]}">MT/LT {data["tappingTermMs"]}ms · Combo {data["comboTimeoutMs"]}ms</text>',
    ]

    lines.extend(render_board_svg(l0, data["baseLabels"], t, pad_x, board_y, key_h))

    lines.append(
        f'  <line x1="{pad_x}" y1="{divider_y}" x2="{width - pad_x}" y2="{divider_y}" stroke="{t["divider"]}" stroke-width="1" />'
    )
    lines.append(
        f'  <text x="{pad_x}" y="{combo_header_y}" font-size="14" font-weight="700" fill="{t["fg"]}">对称并击 · Combos（{len(combos)} 组，仅 L0 生效）</text>'
    )
    lines.append(
        f'  <text x="{width - pad_x}" y="{combo_header_y}" text-anchor="end" font-size="12" fill="{t["muted"]}">{data["comboTimeoutMs"]}ms 内同时按下左右对称键</text>'
    )

    for idx, c in enumerate(combos):
        r, col = divmod(idx, cols)
        px = pad_x + col * (pill_w + pill_gap)
        py = pills_y + r * (pill_h + pill_gap)
        badge_w = 56
        lines.append(
            f'  <rect x="{px:.1f}" y="{py:.1f}" width="{pill_w:.1f}" height="{pill_h}" rx="7" '
            f'fill="{t["pill_bg"]}" stroke="{t["key_border"]}" stroke-width="1" />'
        )
        lines.append(
            f'  <rect x="{px + 4:.1f}" y="{py + 4:.1f}" width="{badge_w}" height="{pill_h - 8}" rx="5" '
            f'fill="{t["pill_pair_bg"]}" />'
        )
        lines.append(
            f'  <text x="{px + 4 + badge_w / 2:.1f}" y="{py + pill_h / 2:.1f}" text-anchor="middle" '
            f'dominant-baseline="middle" font-size="12" font-weight="700" class="mono" fill="{t["pill_pair_fg"]}">{esc(c["pair"])}</text>'
        )
        lines.append(
            f'  <text x="{px + badge_w + 12:.1f}" y="{py + pill_h / 2:.1f}" dominant-baseline="middle" '
            f'font-size="12" font-weight="500" fill="{t["fg"]}">{esc(c["label"])}</text>'
        )

    lines.append("</svg>\n")
    return "\n".join(lines)


def render_layers_svg(data: dict, theme_name: str) -> str:
    t = THEMES[theme_name]
    width = 860
    pad_x = 32
    key_h = 48
    board_h = 3 * key_h + 2 * 6  # 156
    header_h = 44
    block_gap = 26

    fn_layers = data["layers"][1:]
    height = 24 + len(fn_layers) * (header_h + board_h) + (len(fn_layers) - 1) * block_gap + 24

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f'  <style>text {{ font-family: {FONT_SANS}; }} .mono {{ font-family: {FONT_MONO}; }}</style>',
        f'  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="12" fill="{t["canvas"]}" stroke="{t["border"]}" />',
    ]

    y = 24
    for i, layer in enumerate(fn_layers):
        if i > 0:
            div_y = y - block_gap // 2
            lines.append(
                f'  <line x1="{pad_x}" y1="{div_y}" x2="{width - pad_x}" y2="{div_y}" stroke="{t["divider"]}" stroke-width="1" />'
            )
        lines.append(
            f'  <text x="{pad_x}" y="{y + 15}" font-size="14" font-weight="700" fill="{t["fg"]}">{esc(layer["title"])}</text>'
        )
        lines.append(
            f'  <text x="{pad_x}" y="{y + 33}" font-size="12" fill="{t["muted"]}">{esc(layer["trigger"])}</text>'
        )
        lines.append(
            f'  <text x="{width - pad_x}" y="{y + 15}" text-anchor="end" font-size="12" fill="{t["muted"]}">{esc(layer["hint"])}</text>'
        )
        lines.extend(render_board_svg(layer, data["baseLabels"], t, pad_x, y + header_h, key_h))
        y += header_h + board_h + block_gap

    lines.append("</svg>\n")
    return "\n".join(lines)


def render_interactive_html(data: dict) -> str:
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <title>X.Tips P31n 交互键位图谱</title>
  <style>
    :root {{
      color-scheme: light dark;
      --bg: #ffffff;
      --surface: #f6f8fa;
      --surface-hover: #eef2f6;
      --border: #d0d7de;
      --divider: #e5e9ef;
      --fg: #1f2328;
      --muted: #59636e;
      --primary: #0969da;
      --primary-fg: #ffffff;
      --combo: #1a7f37;
      --combo-fg: #ffffff;
      --combo-bg: #dafbe1;
      --combo-border: #4ac26b;
      --layer-bg: #ddf4ff;
      --layer-border: #54aeff;
      --sys-bg: #fff8c5;
      --sys-border: #d4a72c;
      --macro-bg: #fbefff;
      --macro-border: #c297ff;
      --trig-bg: #eef6ff;
      --none-bg: #fafbfc;
      --none-border: #e5e9ef;
      --none-fg: #9aa3ad;
      --vw: 100vw;
      --vh: 100dvh;
    }}
    @media (prefers-color-scheme: dark) {{
      :root:not([data-theme="light"]) {{
        --bg: #0d1117;
        --surface: #161b22;
        --surface-hover: #1f2630;
        --border: #30363d;
        --divider: #21262d;
        --fg: #e6edf3;
        --muted: #8b949e;
        --primary: #388bfd;
        --primary-fg: #ffffff;
        --combo: #238636;
        --combo-fg: #ffffff;
        --combo-bg: #122d1f;
        --combo-border: #3fb950;
        --layer-bg: #12263f;
        --layer-border: #388bfd;
        --sys-bg: #2b2210;
        --sys-border: #9e6a03;
        --macro-bg: #261a36;
        --macro-border: #8957e5;
        --trig-bg: #132238;
        --none-bg: #0d1117;
        --none-border: #21262d;
        --none-fg: #484f58;
      }}
    }}
    :root[data-theme="dark"] {{
      --bg: #0d1117;
      --surface: #161b22;
      --surface-hover: #1f2630;
      --border: #30363d;
      --divider: #21262d;
      --fg: #e6edf3;
      --muted: #8b949e;
      --primary: #388bfd;
      --primary-fg: #ffffff;
      --combo: #238636;
      --combo-fg: #ffffff;
      --combo-bg: #122d1f;
      --combo-border: #3fb950;
      --layer-bg: #12263f;
      --layer-border: #388bfd;
      --sys-bg: #2b2210;
      --sys-border: #9e6a03;
      --macro-bg: #261a36;
      --macro-border: #8957e5;
      --trig-bg: #132238;
      --none-bg: #0d1117;
      --none-border: #21262d;
      --none-fg: #484f58;
    }}
    * {{ box-sizing: border-box; -webkit-tap-highlight-color: transparent; }}
    html, body {{
      margin: 0;
      padding: 0;
      width: 100%;
      max-width: 100%;
      overflow-x: hidden;
      background: var(--bg);
      color: var(--fg);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
      font-size: 14px;
      line-height: 1.5;
      -webkit-font-smoothing: antialiased;
    }}
    .app-shell {{
      width: 100%;
      max-width: 100%;
      min-height: 100%;
      overflow-x: hidden;
      background: var(--bg);
    }}
    .wrap {{
      width: 100%;
      max-width: 920px;
      margin: 0 auto;
      padding: max(20px, env(safe-area-inset-top)) max(16px, env(safe-area-inset-right)) max(28px, env(safe-area-inset-bottom)) max(16px, env(safe-area-inset-left));
    }}
    header {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 14px;
    }}
    .title-group {{ min-width: 0; }}
    h1 {{
      margin: 0;
      font-size: 18px;
      font-weight: 700;
      line-height: 1.25;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }}
    .subtitle {{
      color: var(--muted);
      font-size: 12px;
      margin-top: 2px;
    }}
    .header-actions {{
      display: flex;
      align-items: center;
      gap: 6px;
      flex: 0 0 auto;
    }}
    .icon-btn {{
      appearance: none;
      width: 34px;
      height: 34px;
      padding: 0;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--fg);
      border-radius: 8px;
      cursor: pointer;
      text-decoration: none;
      touch-action: manipulation;
      transition: border-color 120ms ease, background-color 120ms ease, color 120ms ease;
    }}
    @media (hover: hover) {{
      .icon-btn:hover {{
        background: var(--surface-hover);
        border-color: var(--primary);
      }}
    }}
    .icon-btn:active {{ transform: translateY(1px); }}
    .icon-btn.active {{
      background: var(--primary);
      border-color: var(--primary);
      color: var(--primary-fg);
    }}
    .icon-btn svg {{
      width: 17px;
      height: 17px;
      display: block;
    }}
    .tabs {{
      display: flex;
      align-items: center;
      gap: 6px;
      overflow-x: auto;
      white-space: nowrap;
      padding-bottom: 11px;
      border-bottom: 1px solid var(--divider);
      margin-bottom: 12px;
      -webkit-overflow-scrolling: touch;
      scrollbar-width: none;
    }}
    .tabs::-webkit-scrollbar {{ display: none; }}
    .tab {{
      appearance: none;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--muted);
      border-radius: 7px;
      padding: 5px 10px;
      font-size: 12px;
      font-weight: 500;
      cursor: pointer;
      flex: 0 0 auto;
      touch-action: manipulation;
    }}
    @media (hover: hover) {{
      .tab:hover {{ color: var(--fg); background: var(--surface-hover); }}
    }}
    .tab.active {{
      background: var(--primary);
      color: var(--primary-fg);
      border-color: var(--primary);
      font-weight: 600;
    }}
    .tab.is-combo.active {{
      background: var(--combo);
      color: var(--combo-fg);
      border-color: var(--combo);
    }}
    .meta {{
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      justify-content: space-between;
      gap: 4px 10px;
      margin-bottom: 11px;
      font-size: 12px;
    }}
    .meta-main {{
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      gap: 2px 8px;
    }}
    .meta-title {{ font-weight: 700; font-size: 14px; }}
    .meta-muted {{ color: var(--muted); }}
    .board-scroll {{
      width: 100%;
      max-width: 100%;
      min-width: 0;
      overflow-x: auto;
      -webkit-overflow-scrolling: touch;
      padding-bottom: 6px;
      scrollbar-width: thin;
      scrollbar-color: var(--border) transparent;
    }}
    .board-scroll::-webkit-scrollbar {{
      height: 5px;
    }}
    .board-scroll::-webkit-scrollbar-track {{
      background: transparent;
    }}
    .board-scroll::-webkit-scrollbar-thumb {{
      background: var(--border);
      border-radius: 9999px;
    }}
    .kb-grid {{
      display: grid;
      grid-template-columns: repeat(5, minmax(60px, 1fr)) minmax(88px, 1.5fr) repeat(5, minmax(60px, 1fr));
      gap: 7px;
      min-width: 720px;
    }}
    .keycap {{
      appearance: none;
      height: 58px;
      border-radius: 9px;
      border: 1.2px solid var(--border);
      background: var(--surface);
      color: var(--fg);
      padding: 4px;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 2px;
      cursor: pointer;
      user-select: none;
      touch-action: manipulation;
      transition: border-color 120ms ease, background-color 120ms ease, transform 70ms ease;
    }}
    @media (hover: hover) {{
      .keycap:hover {{ border-color: var(--primary); }}
    }}
    .keycap:active {{ transform: translateY(1px); }}
    .keycap.is-none {{
      background: var(--none-bg);
      border-color: var(--none-border);
      color: var(--none-fg);
    }}
    .keycap.is-layer {{
      background: var(--layer-bg);
      border-color: var(--layer-border);
    }}
    .keycap.is-sys {{
      background: var(--sys-bg);
      border-color: var(--sys-border);
    }}
    .keycap.is-macro {{
      background: var(--macro-bg);
      border-color: var(--macro-border);
    }}
    .keycap.is-trigger {{
      background: var(--trig-bg);
      border-color: var(--primary);
    }}
    .keycap.is-none.is-trigger {{
      border-style: dashed;
      color: var(--primary);
    }}
    .keycap.is-combo-peer {{
      background: var(--surface);
      border-color: var(--combo-border);
    }}
    @media (hover: hover) {{
      .keycap.is-combo-peer:hover {{
        border-color: var(--combo);
        background: var(--combo-bg);
      }}
    }}
    .keycap.is-combo-hit {{
      background: var(--combo);
      border-color: var(--combo);
      color: var(--combo-fg);
    }}
    .k-top {{ font-size: 14px; font-weight: 600; line-height: 1.15; }}
    .k-top.compact {{ font-size: 12px; }}
    .k-sub {{ font-size: 12px; color: var(--muted); line-height: 1.1; }}
    .keycap.is-layer .k-sub.accent,
    .keycap.is-trigger .k-sub.accent {{ color: var(--primary); font-weight: 600; }}
    .keycap.is-combo-hit .k-sub {{ color: var(--combo-fg); opacity: 0.92; }}
    .combo-panel {{
      display: none;
      flex-wrap: wrap;
      gap: 6px;
      margin-top: 12px;
      padding-top: 10px;
      border-top: 1px solid var(--divider);
    }}
    .combo-panel.show {{ display: flex; }}
    .combo-pill {{
      appearance: none;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--fg);
      border-radius: 7px;
      padding: 5px 10px;
      font-size: 12px;
      cursor: pointer;
      touch-action: manipulation;
    }}
    @media (hover: hover) {{
      .combo-pill:hover {{ border-color: var(--combo); }}
    }}
    .combo-pill.active {{
      background: var(--combo);
      border-color: var(--combo);
      color: var(--combo-fg);
      font-weight: 600;
    }}
    footer {{
      margin-top: 12px;
      padding-top: 10px;
      border-top: 1px solid var(--divider);
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 6px 12px;
      font-size: 12px;
      color: var(--muted);
    }}
    .portrait-tip {{
      display: none;
      margin-top: 6px;
      font-size: 12px;
      color: var(--muted);
    }}
    .mono {{ font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace; }}

    /* Mobile portrait adaptation */
    @media (max-width: 680px) {{
      .wrap {{
        padding: max(12px, env(safe-area-inset-top)) max(12px, env(safe-area-inset-right)) max(20px, env(safe-area-inset-bottom)) max(12px, env(safe-area-inset-left));
      }}
      header {{ margin-bottom: 10px; }}
      h1 {{ font-size: 16px; }}
      .subtitle {{ display: none; }}
      .icon-btn {{ width: 36px; height: 36px; }}
      .tabs {{ padding-bottom: 9px; margin-bottom: 9px; }}
      .tab {{ padding: 6px 10px; }}
      .meta {{ margin-bottom: 9px; }}
      .meta-title {{ font-size: 13px; }}
      #layer-hint {{ display: none; }}
      .kb-grid {{
        grid-template-columns: repeat(5, minmax(46px, 1fr)) minmax(66px, 1.5fr) repeat(5, minmax(46px, 1fr));
        gap: 4px;
        min-width: 556px;
      }}
      .keycap {{ height: 50px; border-radius: 7px; padding: 2px; }}
      .k-top {{ font-size: 13px; }}
      .k-top.compact {{ font-size: 11px; }}
      .k-sub {{ font-size: 11px; }}
      .portrait-tip {{ display: block; }}
      .combo-pill {{ padding: 6px 10px; }}
    }}

    /* Physical mobile landscape adaptation */
    @media (orientation: landscape) and (max-height: 480px) and (max-width: 960px) {{
      .wrap {{
        max-width: none;
        padding: max(8px, env(safe-area-inset-top)) max(14px, env(safe-area-inset-right)) max(10px, env(safe-area-inset-bottom)) max(14px, env(safe-area-inset-left));
      }}
      header {{ margin-bottom: 6px; }}
      h1 {{ font-size: 15px; }}
      .subtitle {{ display: none; }}
      .icon-btn {{ width: 30px; height: 30px; }}
      .tabs {{ gap: 4px; padding-bottom: 6px; margin-bottom: 6px; }}
      .tab {{ padding: 4px 7px; font-size: 11.5px; }}
      .meta {{ margin-bottom: 6px; }}
      .meta-title {{ font-size: 13px; }}
      #layer-hint {{ display: none; }}
      .board-scroll {{ overflow-x: visible; padding-bottom: 0; }}
      .kb-grid {{
        grid-template-columns: repeat(5, minmax(0, 1fr)) minmax(0, 1.5fr) repeat(5, minmax(0, 1fr));
        gap: 4px;
        min-width: 0;
        width: 100%;
      }}
      .keycap {{ height: 46px; border-radius: 7px; padding: 2px; }}
      .k-top {{ font-size: 13px; }}
      .k-top.compact {{ font-size: 11px; }}
      .k-sub {{ font-size: 11px; }}
      .portrait-tip {{ display: none; }}
      .combo-panel {{ margin-top: 6px; padding-top: 6px; gap: 4px; }}
      .combo-pill {{ padding: 3px 7px; font-size: 11.5px; }}
      footer {{ margin-top: 6px; padding-top: 6px; }}
    }}

    /* Manual landscape mode (compact theater; rotates 90deg automatically on portrait viewports) */
    :root[data-landscape="true"] body {{
      overflow: hidden;
    }}
    :root[data-landscape="true"] .app-shell {{
      position: fixed;
      inset: 0;
      overflow-y: auto;
      overflow-x: hidden;
      -webkit-overflow-scrolling: touch;
      z-index: 20;
    }}
    :root[data-landscape="true"][data-rotate="true"] .app-shell {{
      inset: auto;
      top: 0;
      left: 0;
      width: var(--vh);
      max-width: none;
      height: var(--vw);
      transform: translateX(var(--vw)) rotate(90deg);
      transform-origin: top left;
    }}
    :root[data-landscape="true"] .wrap {{
      max-width: 980px;
      padding: 10px 16px 12px;
    }}
    :root[data-landscape="true"][data-rotate="true"] .wrap {{
      max-width: none;
      padding: max(8px, env(safe-area-inset-right)) max(14px, env(safe-area-inset-bottom)) max(10px, env(safe-area-inset-left)) max(14px, env(safe-area-inset-top));
    }}
    :root[data-landscape="true"] header {{ margin-bottom: 6px; }}
    :root[data-landscape="true"] h1 {{ font-size: 15px; }}
    :root[data-landscape="true"] .subtitle {{ display: none; }}
    :root[data-landscape="true"] .icon-btn {{ width: 30px; height: 30px; }}
    :root[data-landscape="true"] .tabs {{ gap: 4px; padding-bottom: 6px; margin-bottom: 6px; }}
    :root[data-landscape="true"] .tab {{ padding: 4px 7px; font-size: 11.5px; }}
    :root[data-landscape="true"] .meta {{ margin-bottom: 6px; }}
    :root[data-landscape="true"] .meta-title {{ font-size: 13px; }}
    :root[data-landscape="true"] #layer-hint {{ display: none; }}
    :root[data-landscape="true"] .board-scroll {{ overflow-x: visible; padding-bottom: 0; }}
    :root[data-landscape="true"] .kb-grid {{
      grid-template-columns: repeat(5, minmax(0, 1fr)) minmax(0, 1.5fr) repeat(5, minmax(0, 1fr));
      gap: 4px;
      min-width: 0;
      width: 100%;
    }}
    :root[data-landscape="true"] .keycap {{ height: 46px; border-radius: 7px; padding: 2px; }}
    :root[data-landscape="true"] .k-top {{ font-size: 13px; }}
    :root[data-landscape="true"] .k-top.compact {{ font-size: 11px; }}
    :root[data-landscape="true"] .k-sub {{ font-size: 11px; }}
    :root[data-landscape="true"] .portrait-tip {{ display: none; }}
    :root[data-landscape="true"] .combo-panel {{ margin-top: 6px; padding-top: 6px; gap: 4px; }}
    :root[data-landscape="true"] .combo-pill {{ padding: 3px 7px; font-size: 11.5px; }}
    :root[data-landscape="true"] footer {{ margin-top: 6px; padding-top: 6px; }}
  </style>
</head>
<body>
  <div class="app-shell">
    <div class="wrap">
      <header>
        <div class="title-group">
          <h1>X.Tips P31n 键位图谱</h1>
          <div class="subtitle">由 <span class="mono">boards/shields/p31n/p31n.keymap</span> 自动生成 · 支持快捷键 <span class="mono">0–8</span> 切层、<span class="mono">C</span> 看并击</div>
        </div>
        <div class="header-actions">
          <button id="rotate-toggle" type="button" class="icon-btn" aria-label="切换横屏模式" aria-pressed="false" title="切换横屏模式"></button>
          <button id="theme-toggle" type="button" class="icon-btn" aria-label="切换明暗主题" title="切换明暗主题"></button>
          <a class="icon-btn" href="https://github.com/xhugoliu/p31n/blob/main/boards/shields/p31n/p31n.keymap" target="_blank" rel="noreferrer" aria-label="查看 p31n.keymap 源码" title="查看源码">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <polyline points="16 18 22 12 16 6" />
              <polyline points="8 6 2 12 8 18" />
              <line x1="14" y1="4" x2="10" y2="20" />
            </svg>
          </a>
        </div>
      </header>

      <div id="tabs" class="tabs"></div>

      <div class="meta">
        <div class="meta-main">
          <span id="layer-title" class="meta-title"></span>
          <span id="layer-trigger" class="meta-muted"></span>
        </div>
        <div id="layer-hint" class="meta-muted"></div>
      </div>

      <div class="board-scroll">
        <div id="keyboard" class="kb-grid"></div>
      </div>
      <div class="portrait-tip">左右滑动浏览完整键位，或点右上角横屏图标整屏查看。</div>

      <div id="combo-panel" class="combo-panel"></div>

      <footer>
        <div id="inspector">点击或悬停按键查看 ZMK 绑定；在默认层点击底排层键可直接跳转对应层。</div>
        <div id="timing" class="mono"></div>
      </footer>
    </div>
  </div>

  <script>
    const DATA = {payload};
    let activeTab = 'L0';
    let activeComboId = DATA.combos[0] ? DATA.combos[0].id : '';
    let landscapeMode = false;

    const ICONS = {{
      sun: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>',
      moon: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.5 14.5A8.5 8.5 0 1 1 9.5 3.5a7 7 0 0 0 11 11z"/></svg>',
      landscape: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="2.5" y="6.5" width="19" height="11" rx="2.2"/><line x1="18.5" y1="10.5" x2="18.5" y2="13.5"/></svg>',
      portrait: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="6.5" y="2.5" width="11" height="19" rx="2.2"/><line x1="10.5" y1="18.5" x2="13.5" y2="18.5"/></svg>'
    }};

    const tabsEl = document.getElementById('tabs');
    const kbEl = document.getElementById('keyboard');
    const titleEl = document.getElementById('layer-title');
    const triggerEl = document.getElementById('layer-trigger');
    const hintEl = document.getElementById('layer-hint');
    const comboPanelEl = document.getElementById('combo-panel');
    const inspectorEl = document.getElementById('inspector');
    const timingEl = document.getElementById('timing');
    const themeToggle = document.getElementById('theme-toggle');
    const rotateToggle = document.getElementById('rotate-toggle');
    const darkMq = window.matchMedia('(prefers-color-scheme: dark)');

    timingEl.textContent = `MT/LT ${{DATA.tappingTermMs}}ms · Combo ${{DATA.comboTimeoutMs}}ms`;

    function isDarkTheme() {{
      const cur = document.documentElement.getAttribute('data-theme');
      return cur ? cur === 'dark' : darkMq.matches;
    }}

    function syncThemeIcon() {{
      const dark = isDarkTheme();
      themeToggle.innerHTML = dark ? ICONS.sun : ICONS.moon;
      const label = dark ? '切换到浅色主题' : '切换到深色主题';
      themeToggle.setAttribute('aria-label', label);
      themeToggle.setAttribute('title', label);
    }}

    try {{
      const saved = localStorage.getItem('p31n-theme');
      if (saved === 'light' || saved === 'dark') {{
        document.documentElement.setAttribute('data-theme', saved);
      }}
    }} catch (_err) {{}}
    syncThemeIcon();

    themeToggle.addEventListener('click', () => {{
      const next = isDarkTheme() ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', next);
      try {{ localStorage.setItem('p31n-theme', next); }} catch (_err) {{}}
      syncThemeIcon();
    }});
    darkMq.addEventListener('change', syncThemeIcon);

    function syncViewportAndRotate() {{
      const root = document.documentElement;
      const vw = Math.round(window.visualViewport ? window.visualViewport.width : window.innerWidth);
      const vh = Math.round(window.visualViewport ? window.visualViewport.height : window.innerHeight);
      root.style.setProperty('--vw', vw + 'px');
      root.style.setProperty('--vh', vh + 'px');

      const shouldRotate = landscapeMode && vh > vw;
      root.setAttribute('data-landscape', landscapeMode ? 'true' : 'false');
      root.setAttribute('data-rotate', shouldRotate ? 'true' : 'false');
      rotateToggle.classList.toggle('active', landscapeMode);
      rotateToggle.setAttribute('aria-pressed', landscapeMode ? 'true' : 'false');
      rotateToggle.innerHTML = landscapeMode ? ICONS.portrait : ICONS.landscape;
      const label = landscapeMode ? '退出横屏模式' : '切换横屏模式';
      rotateToggle.setAttribute('aria-label', label);
      rotateToggle.setAttribute('title', label);
    }}

    rotateToggle.addEventListener('click', () => {{
      landscapeMode = !landscapeMode;
      syncViewportAndRotate();
    }});
    window.addEventListener('resize', syncViewportAndRotate);
    if (window.visualViewport) {{
      window.visualViewport.addEventListener('resize', syncViewportAndRotate);
    }}
    syncViewportAndRotate();

    document.addEventListener('keydown', (e) => {{
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      if (e.key === 'Escape' && landscapeMode) {{
        landscapeMode = false;
        syncViewportAndRotate();
        return;
      }}
      if (e.key >= '0' && e.key <= '8') {{
        const id = 'L' + e.key;
        if (DATA.layers.some(l => l.id === id)) {{
          activeTab = id;
          render();
        }}
      }} else if (e.key === 'c' || e.key === 'C') {{
        activeTab = 'COMBOS';
        render();
      }}
    }});

    function setInspector(text) {{
      inspectorEl.textContent = text;
    }}

    function renderTabs() {{
      const items = [
        ...DATA.layers.map(l => ({{ id: l.id, label: l.short }})),
        {{ id: 'COMBOS', label: `并击 (${{DATA.combos.length}})` }}
      ];
      tabsEl.innerHTML = '';
      let activeBtn = null;
      items.forEach(item => {{
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.textContent = item.label;
        const isActive = item.id === activeTab;
        btn.className = 'tab' + (item.id === 'COMBOS' ? ' is-combo' : '') + (isActive ? ' active' : '');
        btn.addEventListener('click', () => {{
          activeTab = item.id;
          render();
        }});
        if (isActive) activeBtn = btn;
        tabsEl.appendChild(btn);
      }});
      if (activeBtn && typeof activeBtn.scrollIntoView === 'function') {{
        activeBtn.scrollIntoView({{ inline: 'nearest', block: 'nearest' }});
      }}
    }}

    function keyClasses(key, isTrigger, isComboHit, isCombos, hasCombo) {{
      const cls = ['keycap'];
      if (isCombos) {{
        if (isComboHit) cls.push('is-combo-hit');
        else if (hasCombo) cls.push('is-combo-peer');
        else cls.push('is-none');
        return cls.join(' ');
      }}
      if (key.kind === 'none') cls.push('is-none');
      else if (key.kind === 'layer') cls.push('is-layer');
      else if (key.kind === 'sys') cls.push('is-sys');
      else if (key.kind === 'macro') cls.push('is-macro');
      if (isTrigger) cls.push('is-trigger');
      return cls.join(' ');
    }}

    function renderKeyboard() {{
      kbEl.innerHTML = '';
      const isCombos = activeTab === 'COMBOS';
      const layer = isCombos ? DATA.layers[0] : DATA.layers.find(l => l.id === activeTab);
      const selectedCombo = DATA.combos.find(c => c.id === activeComboId);
      const hitSet = new Set(isCombos && selectedCombo ? selectedCombo.keys : []);

      const slots = [
        0, 1, 2, 3, 4, null, 5, 6, 7, 8, 9,
        10, 11, 12, 13, 14, null, 15, 16, 17, 18, 19,
        20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30
      ];

      slots.forEach(idx => {{
        if (idx === null) {{
          kbEl.appendChild(document.createElement('div'));
          return;
        }}
        const key = layer.keys[idx];
        const base = DATA.baseLabels[idx];
        const isTrigger = !isCombos && layer.triggers.includes(idx);
        const isHit = hitSet.has(idx);
        const comboOfKey = isCombos ? DATA.combos.find(c => c.keys.includes(idx)) : null;

        const btn = document.createElement('button');
        btn.type = 'button';
        btn.dataset.idx = String(idx);
        btn.className = keyClasses(key, isTrigger, isHit, isCombos, Boolean(comboOfKey));

        const tapText = isCombos
          ? base
          : (isTrigger && key.kind === 'none' ? '按住' : key.tap);
        if (tapText) {{
          const top = document.createElement('span');
          top.className = 'k-top' + (tapText.length > 4 ? ' compact' : '');
          top.textContent = tapText;
          btn.appendChild(top);
        }}

        const subText = isCombos
          ? (isHit ? selectedCombo.short : (comboOfKey ? comboOfKey.pair.replace(/\\s+/g, '') : ''))
          : (activeTab === 'L0'
              ? (key.sub || '')
              : (isTrigger && key.kind !== 'none' ? '按住' : (key.sub || '')));

        if (subText) {{
          const sub = document.createElement('span');
          const accent = (!isCombos && ((activeTab === 'L0' && key.kind === 'layer') || isTrigger));
          sub.className = 'k-sub' + (accent ? ' accent' : '');
          sub.textContent = subText;
          btn.appendChild(sub);
        }}

        btn.addEventListener('mouseenter', () => {{
          if (isCombos) {{
            if (comboOfKey) {{
              activeComboId = comboOfKey.id;
              renderCombos();
              highlightCombos();
              setInspector(`${{comboOfKey.pair}} → ${{comboOfKey.label}} (${{comboOfKey.code}})`);
            }} else {{
              setInspector(`键位 #${{idx}} [${{base}}] 无并击绑定`);
            }}
          }} else {{
            const trigNote = isTrigger ? ' · 当前层按住触发键' : '';
            setInspector(`#${{idx}} [${{base}}] → ${{key.code}}${{trigNote}}`);
          }}
        }});

        btn.addEventListener('click', () => {{
          if (isCombos) {{
            if (comboOfKey) {{
              activeComboId = comboOfKey.id;
              render();
            }}
            return;
          }}
          if (activeTab === 'L0' && key.jump) {{
            activeTab = key.jump;
            render();
          }} else {{
            const trigNote = isTrigger ? ' · 当前层按住触发键' : '';
            setInspector(`#${{idx}} [${{base}}] → ${{key.code}}${{trigNote}}`);
          }}
        }});

        kbEl.appendChild(btn);
      }});
    }}

    function highlightCombos() {{
      const selectedCombo = DATA.combos.find(c => c.id === activeComboId);
      const hitSet = new Set(selectedCombo ? selectedCombo.keys : []);
      kbEl.querySelectorAll('button[data-idx]').forEach(btn => {{
        const idx = Number(btn.dataset.idx);
        const hit = hitSet.has(idx);
        const key = DATA.layers[0].keys[idx];
        const comboOfKey = DATA.combos.find(c => c.keys.includes(idx));
        btn.className = keyClasses(key, false, hit, true, Boolean(comboOfKey));
        const spans = btn.querySelectorAll('span');
        if (spans[1]) {{
          spans[1].textContent = hit ? selectedCombo.short : (comboOfKey ? comboOfKey.pair.replace(/\\s+/g, '') : '');
        }}
      }});
    }}

    function renderCombos() {{
      comboPanelEl.innerHTML = '';
      DATA.combos.forEach(c => {{
        const pill = document.createElement('button');
        pill.type = 'button';
        pill.className = 'combo-pill' + (c.id === activeComboId ? ' active' : '');
        pill.textContent = `${{c.pair}} · ${{c.label}}`;
        const activate = () => {{
          activeComboId = c.id;
          renderCombos();
          highlightCombos();
          setInspector(`${{c.pair}} → ${{c.label}} (${{c.code}})`);
        }};
        pill.addEventListener('mouseenter', activate);
        pill.addEventListener('click', activate);
        comboPanelEl.appendChild(pill);
      }});
    }}

    function render() {{
      renderTabs();
      if (activeTab === 'COMBOS') {{
        titleEl.textContent = `对称并击 · Combos（${{DATA.combos.length}} 组，仅 L0 生效）`;
        triggerEl.textContent = `${{DATA.comboTimeoutMs}}ms 内同时按下左右对称键触发`;
        hintEl.textContent = '悬停或点击下方标签高亮物理键位';
        comboPanelEl.classList.add('show');
        renderKeyboard();
        renderCombos();
        const c = DATA.combos.find(x => x.id === activeComboId);
        if (c) setInspector(`${{c.pair}} → ${{c.label}} (${{c.code}})`);
      }} else {{
        const layer = DATA.layers.find(l => l.id === activeTab);
        titleEl.textContent = layer.title;
        triggerEl.textContent = layer.trigger;
        hintEl.textContent = layer.hint;
        comboPanelEl.classList.remove('show');
        renderKeyboard();
        setInspector(activeTab === 'L0'
          ? '点击或悬停按键查看 ZMK 绑定；点击底排层键可直接跳转对应层。'
          : `${{layer.title}} · 蓝色边框为当前层按住触发键，中键可锁定/解锁。`);
      }}
    }}

    render();
  </script>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Render P31n keymap SVGs and interactive HTML.")
    parser.add_argument("--check", action="store_true", help="Exit non-zero if generated files differ.")
    args = parser.parse_args()

    data = parse_keymap()
    outputs = {
        DOCS_DIR / ".nojekyll": "",
        DOCS_DIR / "keymap-overview-light.svg": render_overview_svg(data, "light"),
        DOCS_DIR / "keymap-overview-dark.svg": render_overview_svg(data, "dark"),
        DOCS_DIR / "keymap-layers-light.svg": render_layers_svg(data, "light"),
        DOCS_DIR / "keymap-layers-dark.svg": render_layers_svg(data, "dark"),
        DOCS_DIR / "index.html": render_interactive_html(data),
    }

    if args.check:
        stale = [p for p, content in outputs.items() if not p.exists() or p.read_text(encoding="utf-8") != content]
        if stale:
            print("Out-of-date generated keymap docs:", file=sys.stderr)
            for p in stale:
                print(f"  {p.relative_to(ROOT)}", file=sys.stderr)
            return 1
        print("Keymap docs are up to date.")
        return 0

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    for path, content in outputs.items():
        path.write_text(content, encoding="utf-8")
        print(f"Wrote {path.relative_to(ROOT)} ({len(content.encode('utf-8'))} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
