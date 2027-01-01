#!/usr/bin/env python3
"""Generate CrAnE-inspired monochrome SVG keymap sheets, brand mark, and standalone bilingual interactive HTML from p31n.keymap."""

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
        "tag": "BASE",
        "short": {"zh": "L0 默认", "en": "L0 Base"},
        "short_role": {"zh": "默认", "en": "Base"},
        "title": {"zh": "Layer 0 · 默认层", "en": "Layer 0 · Base Layer"},
        "hint": {
            "zh": "点击底排层键可直跳对应层",
            "en": "Click bottom-row layer keys to jump",
        },
    },
    "fn1_layer": {
        "tag": "EDIT-R",
        "short": {"zh": "L1 编辑右", "en": "L1 Edit R"},
        "short_role": {"zh": "编辑右", "en": "Edit R"},
        "title": {"zh": "Layer 1 · 右手编辑与括号", "en": "Layer 1 · Right Edit & Brackets"},
        "hint": {
            "zh": "顶/底排 Bksp/Enter/Del，中排 [ ] \\，N 位空格",
            "en": "Bksp/Enter/Del top & bottom · [ ] \\ home · Space on N",
        },
    },
    "fn2_layer": {
        "tag": "EDIT-L",
        "short": {"zh": "L2 编辑左", "en": "L2 Edit L"},
        "short_role": {"zh": "编辑左", "en": "Edit L"},
        "title": {"zh": "Layer 2 · 左手编辑与符号", "en": "Layer 2 · Left Edit & Symbols"},
        "hint": {
            "zh": "顶/底排 Esc/`/Tab，中排 ' - =，B 位空格",
            "en": "Esc/`/Tab top & bottom · ' - = home · Space on B",
        },
    },
    "fn3_layer": {
        "tag": "NUM",
        "short": {"zh": "L3 数字", "en": "L3 Numpad"},
        "short_role": {"zh": "数字", "en": "Numpad"},
        "title": {"zh": "Layer 3 · 数字小键盘", "en": "Layer 3 · Numpad & Operators"},
        "hint": {
            "zh": "右手 3×3 数字小键盘 + 四则运算",
            "en": "Right-hand 3×3 numpad + arithmetic operators",
        },
    },
    "fn4_layer": {
        "tag": "FUNC",
        "short": {"zh": "L4 功能键", "en": "L4 Fn"},
        "short_role": {"zh": "功能键", "en": "Fn"},
        "title": {"zh": "Layer 4 · 功能键 F1–F24", "en": "Layer 4 · Function Keys F1–F24"},
        "hint": {
            "zh": "HKRO 保证 F13–F24 完整可用",
            "en": "HKRO ensures full F13–F24 support",
        },
    },
    "fn5_layer": {
        "tag": "MEDIA",
        "short": {"zh": "L5 媒体/宏", "en": "L5 Media"},
        "short_role": {"zh": "媒体/宏", "en": "Media"},
        "title": {"zh": "Layer 5 · 媒体、亮度与宏", "en": "Layer 5 · Media, Brightness & Macros"},
        "hint": {
            "zh": "m1–m5 公开版为占位文本，个人版由私有宏覆盖",
            "en": "m1–m5 use placeholders in public builds, overridden in personal builds",
        },
    },
    "fn6_layer": {
        "tag": "MOUSE",
        "short": {"zh": "L6 鼠标", "en": "L6 Mouse"},
        "short_role": {"zh": "鼠标", "en": "Mouse"},
        "title": {"zh": "Layer 6 · 鼠标与滚轮", "en": "Layer 6 · Mouse & Scroll"},
        "hint": {
            "zh": "左手 B/V/C/G/F 按键 · 右手光标与四向滚轮",
            "en": "Left clicks (B/V/C/G/F) · right pointer & 4-way scroll",
        },
    },
    "fn7_layer": {
        "tag": "NAV",
        "short": {"zh": "L7 方向", "en": "L7 Nav"},
        "short_role": {"zh": "方向", "en": "Nav"},
        "title": {"zh": "Layer 7 · 方向与导航", "en": "Layer 7 · Navigation & Arrows"},
        "hint": {
            "zh": "左手十字方向 + 翻页 / 右手修饰键",
            "en": "Left arrows + paging / right modifiers",
        },
    },
    "fn8_layer": {
        "tag": "SYS",
        "short": {"zh": "L8 系统", "en": "L8 System"},
        "short_role": {"zh": "系统", "en": "Sys"},
        "title": {"zh": "Layer 8 · 系统与蓝牙", "en": "Layer 8 · System & Bluetooth"},
        "hint": {
            "zh": "按住中键再按 O 进入 Bootloader",
            "en": "Hold center key + O to enter Bootloader",
        },
    },
}

KEY_LABELS_SHARED = {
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
    "PSCRN": "PrtSc",
}

KEY_LABELS_I18N = {
    "C_REWIND": ("快退", "Prev"),
    "C_PP": ("播/停", "Play"),
    "C_FF": ("快进", "Next"),
    "C_BRI_DN": ("亮-", "Bri-"),
    "C_BRI_UP": ("亮+", "Bri+"),
    "C_VOL_DN": ("音-", "Vol-"),
    "C_VOL_UP": ("音+", "Vol+"),
    "C_MUTE": ("静音", "Mute"),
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
    "quote_pair": {
        "label": {"zh": '"" 光标中置', "en": '"" Auto-Center'},
        "short": {"zh": '""', "en": '""'},
        "desc": {
            "zh": "&quote_pair → LS(SQT) LS(SQT) LEFT",
            "en": "&quote_pair → LS(SQT) LS(SQT) LEFT",
        },
        "pairMacro": True,
    },
    "m6": {
        "label": {"zh": "( ) 光标中置", "en": "( ) Auto-Center"},
        "short": {"zh": "()", "en": "()"},
        "desc": {
            "zh": "&m6 → LS(N9) LS(N0) LEFT",
            "en": "&m6 → LS(N9) LS(N0) LEFT",
        },
        "pairMacro": True,
    },
    "m10": {
        "label": {"zh": "宏 m10", "en": "Macro m10"},
        "short": {"zh": "m10", "en": "m10"},
        "desc": {
            "zh": "&m10（公开版：⌘Space → ⌘4）",
            "en": "&m10 (Public: ⌘Space → ⌘4)",
        },
        "pairMacro": False,
    },
    "screenshot_region": {
        "label": {"zh": "区域截图", "en": "Region Shot"},
        "short": {"zh": "区域截", "en": "Region"},
        "desc": {"zh": "&screenshot_region → ⌘⇧4", "en": "&screenshot_region → ⌘⇧4"},
        "pairMacro": False,
    },
    "screenshot_window": {
        "label": {"zh": "窗口截图", "en": "Window Shot"},
        "short": {"zh": "窗口截", "en": "Window"},
        "desc": {
            "zh": "&screenshot_window → ⌘⇧4 + Space",
            "en": "&screenshot_window → ⌘⇧4 + Space",
        },
        "pairMacro": False,
    },
    "screenshot_toolbar": {
        "label": {"zh": "截屏工具栏", "en": "Capture Bar"},
        "short": {"zh": "截屏栏", "en": "Bar"},
        "desc": {"zh": "&screenshot_toolbar → ⌘⇧5", "en": "&screenshot_toolbar → ⌘⇧5"},
        "pairMacro": False,
    },
    "screenshot_full": {
        "label": {"zh": "全屏截图", "en": "Full Shot"},
        "short": {"zh": "全屏截", "en": "Full"},
        "desc": {"zh": "&screenshot_full → ⌘⇧3", "en": "&screenshot_full → ⌘⇧3"},
        "pairMacro": False,
    },
    "screenshot_touchbar": {
        "label": {"zh": "触控栏截图", "en": "Touch Bar"},
        "short": {"zh": "触控截", "en": "TBar"},
        "desc": {"zh": "&screenshot_touchbar → ⌘⇧6", "en": "&screenshot_touchbar → ⌘⇧6"},
        "pairMacro": False,
    },
}

COMBO_FRIENDLY = {
    "LC(UP)": {"label": {"zh": "调度中心", "en": "Mission Ctrl"}, "short": {"zh": "调度", "en": "Exposé"}},
    "LG(SPACE)": {"label": {"zh": "⌘ Space", "en": "⌘ Space"}, "short": {"zh": "⌘Spc", "en": "⌘Spc"}},
    "LC(SPACE)": {"label": {"zh": "⌃ Space", "en": "⌃ Space"}, "short": {"zh": "⌃Spc", "en": "⌃Spc"}},
    "LG(SEMI)": {"label": {"zh": "⌘ ;", "en": "⌘ ;"}, "short": {"zh": "⌘;", "en": "⌘;"}},
    "SPACE": {"label": {"zh": "Space", "en": "Space"}, "short": {"zh": "Space", "en": "Space"}},
}

MOUSE_MOVE = {
    "MOVE_UP": ("鼠↑", "Ptr↑"),
    "MOVE_DOWN": ("鼠↓", "Ptr↓"),
    "MOVE_LEFT": ("鼠←", "Ptr←"),
    "MOVE_RIGHT": ("鼠→", "Ptr→"),
}

MOUSE_SCROLL = {
    "SCRL_UP": ("滚↑", "Scr↑"),
    "SCRL_DOWN": ("滚↓", "Scr↓"),
    "SCRL_LEFT": ("滚←", "Scr←"),
    "SCRL_RIGHT": ("滚→", "Scr→"),
}

MOUSE_BTN = {
    "LCLK": ("左键", "LClk"),
    "RCLK": ("右键", "RClk"),
    "MCLK": ("中键", "MClk"),
    "MB4": ("MB4", "MB4"),
    "MB5": ("MB5", "MB5"),
}


def strip_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"//.*", "", text)
    return text


def format_keycode(expr: str, lang: str = "zh") -> str:
    expr = expr.strip()
    if expr in KEY_LABELS_SHARED:
        return KEY_LABELS_SHARED[expr]
    if expr in KEY_LABELS_I18N:
        zh, en = KEY_LABELS_I18N[expr]
        return zh if lang == "zh" else en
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
        base = format_keycode(cur, lang)
        return "".join(sym for _, sym in mods) + base

    return expr


def bi(zh: str, en: str) -> dict[str, str]:
    return {"zh": zh, "en": en}


def parse_binding(raw: str, macros: dict[str, str], layer_names: list[str]) -> dict:
    code = " ".join(raw.split())
    parts = code.split()
    beh = parts[0]

    if beh in ("&none", "&trans"):
        tok = "" if beh == "&none" else "▽"
        return {
            "tap": bi(tok, tok),
            "sub": bi("", ""),
            "kind": "none",
            "code": bi(code, code),
            "rawCode": code,
        }

    if beh == "&kp":
        kc = parts[1]
        zh = format_keycode(kc, "zh")
        en = format_keycode(kc, "en")
        is_mod = kc in MOD_BASE or bool(re.fullmatch(r"[LR][CAGS]\([LR](?:ALT|GUI|SHFT|CTRL)\)", kc))
        return {
            "tap": bi(zh, en),
            "sub": bi("", ""),
            "kind": "mod" if is_mod else "act",
            "code": bi(code, code),
            "rawCode": code,
        }

    if beh == "&mt":
        mod, tap = parts[1], parts[2]
        return {
            "tap": bi(format_keycode(tap, "zh"), format_keycode(tap, "en")),
            "sub": bi(format_keycode(mod, "zh"), format_keycode(mod, "en")),
            "kind": "mod",
            "code": bi(code, code),
            "rawCode": code,
        }

    if beh == "&lt":
        layer_idx = int(parts[1])
        tap = parts[2]
        return {
            "tap": bi(format_keycode(tap, "zh"), format_keycode(tap, "en")),
            "sub": bi(f"L{layer_idx}", f"L{layer_idx}"),
            "kind": "layer",
            "jump": f"L{layer_idx}",
            "layerTarget": layer_idx,
            "code": bi(code, code),
            "rawCode": code,
        }

    if beh == "&mo":
        layer_idx = int(parts[1])
        role_zh, role_en = "系统", "Sys"
        if layer_idx < len(layer_names):
            meta = LAYER_META.get(layer_names[layer_idx], {})
            role = meta.get("short_role", {})
            role_zh = role.get("zh", f"L{layer_idx}")
            role_en = role.get("en", f"L{layer_idx}")
        return {
            "tap": bi(f"mo L{layer_idx}", f"mo L{layer_idx}"),
            "sub": bi(role_zh, role_en),
            "kind": "layer",
            "jump": f"L{layer_idx}",
            "layerTarget": layer_idx,
            "code": bi(code, code),
            "rawCode": code,
        }

    if beh == "&tog":
        layer_idx = int(parts[1])
        return {
            "tap": bi(f"tog {layer_idx}", f"tog {layer_idx}"),
            "sub": bi("锁定", "Lock"),
            "kind": "tog",
            "code": bi(code, code),
            "rawCode": code,
        }

    if beh == "&mmv":
        zh, en = MOUSE_MOVE.get(parts[1], (parts[1], parts[1]))
        return {"tap": bi(zh, en), "sub": bi("", ""), "kind": "act", "code": bi(code, code), "rawCode": code}

    if beh == "&msc":
        zh, en = MOUSE_SCROLL.get(parts[1], (parts[1], parts[1]))
        return {"tap": bi(zh, en), "sub": bi("", ""), "kind": "act", "code": bi(code, code), "rawCode": code}

    if beh == "&mkp":
        zh, en = MOUSE_BTN.get(parts[1], (parts[1], parts[1]))
        return {"tap": bi(zh, en), "sub": bi("", ""), "kind": "act", "code": bi(code, code), "rawCode": code}

    if beh == "&bt":
        if parts[1] == "BT_SEL":
            tok = f"BT {parts[2]}"
            return {"tap": bi(tok, tok), "sub": bi("", ""), "kind": "sys", "code": bi(code, code), "rawCode": code}
        if parts[1] == "BT_CLR":
            return {
                "tap": bi("BT清", "BT Clr"),
                "sub": bi("", ""),
                "kind": "sys",
                "danger": True,
                "code": bi(code, code),
                "rawCode": code,
            }
        return {"tap": bi(parts[1], parts[1]), "sub": bi("", ""), "kind": "sys", "code": bi(code, code), "rawCode": code}

    if beh == "&out":
        label = "BLE" if parts[1] == "OUT_BLE" else ("USB" if parts[1] == "OUT_USB" else parts[1])
        return {"tap": bi(label, label), "sub": bi("", ""), "kind": "sys", "code": bi(code, code), "rawCode": code}

    if beh == "&bootloader":
        return {
            "tap": bi("Boot", "Boot"),
            "sub": bi("", ""),
            "kind": "sys",
            "danger": True,
            "code": bi(code, code),
            "rawCode": code,
        }

    name = beh.lstrip("&")
    if re.fullmatch(r"m[1-5]", name):
        n = name[1:]
        return {
            "tap": bi(name, name),
            "sub": bi("宏", "Macro"),
            "kind": "macro",
            "code": bi(
                f"&{name}（公开版：PLACEHOLDER{n}，个人版由私有宏覆盖）",
                f"&{name} (Public: PLACEHOLDER{n}, overridden in personal builds)",
            ),
            "rawCode": code,
        }
    if name in MACRO_INFO:
        info = MACRO_INFO[name]
        item = {
            "tap": info["short"],
            "sub": bi("", ""),
            "kind": "macro",
            "code": info["desc"],
            "rawCode": code,
            "label": info["label"],
        }
        if info.get("pairMacro"):
            item["pairMacro"] = True
        return item

    return {
        "tap": bi(name, name),
        "sub": bi("", ""),
        "kind": "macro" if name in macros else "act",
        "code": bi(code, code),
        "rawCode": code,
    }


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

    base_labels_zh = [k["tap"]["zh"] if i != 25 else "中" for i, k in enumerate(parsed_layers[0][1])]
    base_labels_en = [k["tap"]["en"] if i != 25 else "Mid" for i, k in enumerate(parsed_layers[0][1])]

    layers = []
    for idx, (name, keys) in enumerate(parsed_layers):
        meta = LAYER_META.get(
            name,
            {
                "tag": f"L{idx}",
                "short": bi(f"L{idx}", f"L{idx}"),
                "short_role": bi(f"L{idx}", f"L{idx}"),
                "title": bi(f"Layer {idx} · {name}", f"Layer {idx} · {name}"),
                "hint": bi("", ""),
            },
        )
        trigs = triggers_by_layer.get(idx, [])
        if idx == 0:
            trig_zh = "主字母层 · 顶排与 C/, 长按修饰，其余底排长按切层"
            trig_en = "Alpha layer · Hold top row & C/, for mods, bottom row for layers"
            hold_badge_zh = "31-KEY"
            hold_badge_en = "31-KEY"
        else:
            trig_names_zh = " / ".join("中键 1.5u" if t == 25 else base_labels_zh[t] for t in trigs) or "无直接触发键"
            trig_names_en = " / ".join("Center 1.5u" if t == 25 else base_labels_en[t] for t in trigs) or "No direct trigger"
            has_tog = keys[25]["rawCode"].startswith("&tog ")
            trig_zh = f"按住 {trig_names_zh} 进入" + (f" · 中键 tog {idx} 锁定/解锁" if has_tog else "")
            trig_en = f"Hold {trig_names_en}" + (f" · Center tog {idx} lock" if has_tog else "")
            short_trig = "/".join("1.5u" if t == 25 else base_labels_en[t] for t in trigs) or "-"
            hold_badge_zh = f"按住 {short_trig}"
            hold_badge_en = f"HOLD {short_trig}"

        hint_zh = meta["hint"]["zh"]
        hint_en = meta["hint"]["en"]
        if name == "fn6_layer":
            hint_zh = f"速度 {move_val} · " + hint_zh
            hint_en = f"Speed {move_val} · " + hint_en

        layers.append(
            {
                "id": f"L{idx}",
                "index": idx,
                "name": name,
                "tag": meta["tag"],
                "short": meta["short"],
                "shortRole": meta["short_role"],
                "title": meta["title"],
                "trigger": bi(trig_zh, trig_en),
                "holdBadge": bi(hold_badge_zh, hold_badge_en),
                "hint": bi(hint_zh, hint_en),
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
            pair = f"{base_labels_en[k1]} + {base_labels_en[k2]}"
            pair_macro = False
            if bind.startswith("&kp "):
                kc = bind.split()[1]
                if kc in COMBO_FRIENDLY:
                    label = COMBO_FRIENDLY[kc]["label"]
                    short = COMBO_FRIENDLY[kc]["short"]
                else:
                    lbl_zh = format_keycode(kc, "zh")
                    lbl_en = format_keycode(kc, "en")
                    label = bi(lbl_zh, lbl_en)
                    short = label
                code_bi = bi(bind, bind)
            else:
                bname = bind.lstrip("&")
                if bname in MACRO_INFO:
                    info = MACRO_INFO[bname]
                    label = info["label"]
                    short = info["short"]
                    code_bi = info["desc"]
                    pair_macro = bool(info.get("pairMacro"))
                else:
                    label = bi(bname, bname)
                    short = bi(bname, bname)
                    code_bi = bi(bind, bind)

            row_group = 2 if k1 >= 20 else (0 if k1 < 10 else 1)
            combos.append(
                {
                    "id": c_id,
                    "keys": [k1, k2],
                    "row": row_group,
                    "pair": pair,
                    "short": short,
                    "label": label,
                    "code": code_bi,
                    "rawCode": bind,
                    "pairMacro": pair_macro,
                    "layers": [int(x) for x in layers_raw.split()],
                }
            )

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
        "baseLabels": {"zh": base_labels_zh, "en": base_labels_en},
        "layers": layers,
        "combos": combos,
    }


# Unified CrAnE Paper & Ink + Physical X.Tips P31n Hardware Tokens
# Light mode places the real physical P31n (slim matte-black PCB, 30 pure-white 1u Choc keycaps,
# monolithic black X.Tips 4-screw controller cover + black 1.5u center key) onto CrAnE drafting paper.
THEMES = {
    "light": {
        "canvas": "#EEEEEE",
        "dot": "#171717",
        "dot_opacity": "0.055",
        "surface": "#E4E4E4",
        "surface_raised": "#F5F5F5",
        # Physical P31n PCB & hardware spine
        "pcb_bg": "#18191C",
        "pcb_bd": "#0E0F11",
        "usbc_bg": "#2B2D33",
        "usbc_bd": "#474A54",
        "bridge_bg": "#1E2025",
        "bridge_bd": "#343740",
        "bridge_top": "#C8CBD2",
        "bridge_main": "#FFFFFF",
        "bridge_sub": "#8D919B",
        "screw_ring": "#4A4D56",
        "screw_core": "#121316",
        # Pure-white 1u keycaps on dark PCB
        "key_bg": "#FFFFFF",
        "key_bd": "#D8D8D8",
        "key_fg": "#171717",
        "key_sub": "#666666",
        "key_layer_bg": "#EFEFEF",
        "key_layer_bd": "#CCCCCC",
        "key_layer_sub": "#171717",
        "center_mo_bg": "#202227",
        "center_mo_bd": "#3D404A",
        "center_mo_fg": "#FFFFFF",
        "center_mo_sub": "#A2A6B0",
        "none_bg": "#222429",
        "none_bd": "#353841",
        "none_dot": "#4E525E",
        "trig_bg": "#101114",
        "trig_bd": "#FFFFFF",
        "trig_fg": "#FFFFFF",
        "trig_sub": "#B8BBC2",
        # Restrained Keymote micro-signals (strictly danger & lock)
        "warn_bg": "#2B1F16",
        "warn_bd": "#B97E4B",
        "warn_ink": "#E8B07B",
        "lock_bg": "#1B252E",
        "lock_bd": "#6D92AF",
        "lock_ink": "#CBE2F2",
        # Outer drafting sheet chrome
        "line": "#CCCCCC",
        "line_strong": "#AAAAAA",
        "divider": "#D6D6D6",
        "ink_primary": "#171717",
        "ink_secondary": "#666666",
        "ink_muted": "#888888",
        "active_fill": "#171717",
        "active_ink": "#EEEEEE",
        "slot_bg": "#EAEAEA",
        "slot_bd": "#CCCCCC",
    },
    "dark": {
        "canvas": "#161616",
        "dot": "#EEEEEE",
        "dot_opacity": "0.05",
        "surface": "#1E1E1E",
        "surface_raised": "#262626",
        # Physical P31n PCB & hardware spine
        "pcb_bg": "#0C0D0F",
        "pcb_bd": "#31333A",
        "usbc_bg": "#22242A",
        "usbc_bd": "#484B55",
        "bridge_bg": "#15171B",
        "bridge_bd": "#31343D",
        "bridge_top": "#A0A4AE",
        "bridge_main": "#EEEEEE",
        "bridge_sub": "#777B85",
        "screw_ring": "#4A4E58",
        "screw_core": "#0D0E10",
        # Keycaps on obsidian PCB
        "key_bg": "#282A2F",
        "key_bd": "#3D4048",
        "key_fg": "#EEEEEE",
        "key_sub": "#9C9FA8",
        "key_layer_bg": "#212328",
        "key_layer_bd": "#454852",
        "key_layer_sub": "#EEEEEE",
        "center_mo_bg": "#141519",
        "center_mo_bd": "#434752",
        "center_mo_fg": "#EEEEEE",
        "center_mo_sub": "#9A9EA8",
        "none_bg": "#131418",
        "none_bd": "#272930",
        "none_dot": "#424650",
        "trig_bg": "#EEEEEE",
        "trig_bd": "#EEEEEE",
        "trig_fg": "#171717",
        "trig_sub": "#555555",
        # Restrained Keymote micro-signals (strictly danger & lock)
        "warn_bg": "#291E15",
        "warn_bd": "#9E6E44",
        "warn_ink": "#DDA26C",
        "lock_bg": "#17222B",
        "lock_bd": "#5D819C",
        "lock_ink": "#A6CDE8",
        # Outer drafting sheet chrome
        "line": "#2F2F2F",
        "line_strong": "#4F4F4F",
        "divider": "#282828",
        "ink_primary": "#EEEEEE",
        "ink_secondary": "#9E9E9E",
        "ink_muted": "#6B6B6B",
        "active_fill": "#EEEEEE",
        "active_ink": "#171717",
        "slot_bg": "#191919",
        "slot_bd": "#2F2F2F",
    },
}

FONT_SANS = '-apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif'
FONT_MONO = 'ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace'


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def is_ascii_only(s: str) -> bool:
    return all(ord(ch) < 128 for ch in s)


def render_brand_icon_svg() -> str:
    """CrAnE-inspired 512x512 squircle brand icon depicting the physical X.Tips P31n
    (exact 1u/1.5u proportions, pure white keycaps, 4-screw black X.Tips center spine + USB-C)
    resting on a matte dark-gray desk mat beneath a translucent symmetric pair of typing hands."""
    u = 30.0
    center_w = 45.0  # Exact 1.5u
    key_h = 30.0     # Exact 1.0u
    gap = 3.0
    pcb_pad = 6.5

    # Inner grid: 10*30 + 45 + 10*3 = 375.0 x (3*30 + 6 = 96.0)
    # Frameless slim PCB: 388.0 x 109.0, dead-centered at (256, 256)
    grid_w = 10 * u + center_w + 10 * gap
    grid_h = 3 * key_h + 2 * gap
    pcb_w = grid_w + pcb_pad * 2
    pcb_h = grid_h + pcb_pad * 2
    bx = 256.0 - pcb_w / 2.0      # 62.0
    by = 256.0 - pcb_h / 2.0      # 201.5
    gx0 = bx + pcb_pad            # 68.5
    gy0 = by + pcb_pad            # 208.0

    def col_x(col: int) -> tuple[float, float]:
        if col < 5:
            return gx0 + col * (u + gap), u
        if col == 5:
            return gx0 + 5 * (u + gap), center_w
        return gx0 + 5 * (u + gap) + center_w + gap + (col - 6) * (u + gap), u

    keys_svg: list[str] = []
    # Top USB-C port lip centered behind the controller cover
    keys_svg.append(
        f'      <rect x="{256 - 12:.1f}" y="{by - 2.2:.1f}" width="24" height="5.2" rx="2.6" '
        f'fill="#2C2E34" stroke="#5A5D66" stroke-width="0.9" />'
    )
    keys_svg.append(
        f'      <rect x="{256 - 7:.1f}" y="{by - 0.5:.1f}" width="14" height="1.6" rx="0.8" fill="#8C909A" opacity="0.55" />'
    )

    for row in range(3):
        ry = gy0 + row * (key_h + gap)
        for col in range(11):
            if col == 5 and row < 2:
                continue
            kx, kw = col_x(col)
            is_center = col == 5 and row == 2
            if is_center:
                # Sculpted matte-black 1.5u Choc center keycap
                keys_svg.append(
                    f'      <rect x="{kx:.1f}" y="{ry:.1f}" width="{kw:.1f}" height="{key_h:.1f}" rx="4.5" '
                    f'fill="url(#p31n-black-cap)" stroke="url(#p31n-black-rim)" stroke-width="1" />'
                )
                keys_svg.append(
                    f'      <rect x="{kx + 4.2:.1f}" y="{ry + 4.0:.1f}" width="{kw - 8.4:.1f}" height="{key_h - 8.0:.1f}" rx="5" '
                    f'fill="url(#p31n-black-dish)" stroke="#FFFFFF" stroke-opacity="0.09" stroke-width="0.7" />'
                )
            else:
                # Pure crisp white 1u square Choc keycap with delicate concave scoop
                keys_svg.append(
                    f'      <rect x="{kx:.1f}" y="{ry:.1f}" width="{kw:.1f}" height="{key_h:.1f}" rx="4.2" '
                    f'fill="url(#p31n-white-cap)" stroke="url(#p31n-white-rim)" stroke-width="0.9" />'
                )
                keys_svg.append(
                    f'      <rect x="{kx + 3.4:.1f}" y="{ry + 3.4:.1f}" width="{kw - 6.8:.1f}" height="{key_h - 6.8:.1f}" rx="3.2" '
                    f'fill="url(#p31n-white-dish)" />'
                )

    # Matte-black 1.5u x (2u+gap) X.Tips controller cover plate with 4 precision M2 corner screws
    plate_x, plate_w = col_x(5)
    plate_h = 2 * key_h + gap  # 63.0
    plate_cx = plate_x + plate_w / 2.0
    keys_svg.append(
        f'      <rect x="{plate_x:.1f}" y="{gy0:.1f}" width="{plate_w:.1f}" height="{plate_h:.1f}" rx="3.5" '
        f'fill="url(#p31n-plate)" stroke="url(#p31n-black-rim)" stroke-width="0.95" />'
    )
    screw_inset = 5.0
    for sx in (plate_x + screw_inset, plate_x + plate_w - screw_inset):
        for sy in (gy0 + screw_inset, gy0 + plate_h - screw_inset):
            keys_svg.append(
                f'      <circle cx="{sx:.1f}" cy="{sy:.1f}" r="2.1" fill="#3B3E46" stroke="#686C78" stroke-width="0.55" />'
            )
            keys_svg.append(
                f'      <circle cx="{sx:.1f}" cy="{sy:.1f}" r="0.95" fill="#121316" />'
            )

    keys_svg.append(
        f'      <text x="{plate_cx:.1f}" y="{gy0 + plate_h * 0.45:.1f}" text-anchor="middle" '
        f'dominant-baseline="middle" class="sans" font-size="11.2" font-weight="700" '
        f'letter-spacing="-0.2" fill="#FFFFFF">X.Tips</text>'
    )
    keys_svg.append(
        f'      <text x="{plate_cx:.1f}" y="{gy0 + plate_h * 0.68:.1f}" text-anchor="middle" '
        f'dominant-baseline="middle" class="mono" font-size="6.4" font-weight="500" '
        f'letter-spacing="0.4" fill="#A6AAB4">P31n</text>'
    )

    keys_block = "\n".join(keys_svg)

    # Translucent left hand traced closely to the user's actual typing posture on the P31n:
    # - Slender close-grouped fingers angled ~40deg inward from bottom-left (pinky < ring ~ middle,
    #   index sweeping smoothly diagonally across F/G to kiss the left rim of X.Tips without covering text,
    #   thumb tucked gently along B beside the black 1.5u center key)
    # - Graceful palm-to-wrist taper sweeping out bottom-left; right hand mirrors across x=256.
    left_hand_path = (
        "M -4 442 "
        "C 24 398, 48 356, 62 316 "
        "C 70 292, 72 268, 79 242 "
        "C 85 220, 94 198, 105 181 "
        "C 112 170, 120 164, 126 166 "
        "C 132 168, 132 175, 127 184 "
        "C 137 169, 149 158, 160 158 "
        "C 168 158, 171 165, 167 175 "
        "C 178 165, 189 161, 197 165 "
        "C 203 169, 203 177, 195 189 "
        "L 188 199 "
        "C 204 194, 221 196, 231 203 "
        "C 237 207, 236 215, 229 222 "
        "C 217 232, 201 244, 189 258 "
        "C 184 264, 185 268, 191 266 "
        "C 202 261, 214 260, 222 264 "
        "C 229 268, 229 276, 223 286 "
        "C 212 304, 196 324, 179 346 "
        "C 160 370, 144 392, 120 426 "
        "C 101 453, 84 478, 70 504 "
        "L -8 504 Z"
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">
  <style>.sans {{ font-family: {FONT_SANS}; }} .mono {{ font-family: {FONT_MONO}; }}</style>
  <defs>
    <clipPath id="p31n-squircle-clip">
      <path d="M179 24 H333 C398 24 434 24 461 51 C488 78 488 114 488 179 V333 C488 398 488 434 461 461 C434 488 398 488 333 488 H179 C114 488 78 488 51 461 C24 434 24 398 24 333 V179 C24 114 24 78 51 51 C78 24 114 24 179 24 Z"/>
    </clipPath>
    <!-- Smooth matte dark-gray desk mat surface matching user's desk pad -->
    <radialGradient id="p31n-deskmat" cx="48%" cy="32%" r="76%">
      <stop offset="0%" stop-color="#4B4D52"/>
      <stop offset="52%" stop-color="#37393E"/>
      <stop offset="100%" stop-color="#25272B"/>
    </radialGradient>
    <linearGradient id="p31n-squircle-rim" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.26"/>
      <stop offset="32%" stop-color="#FFFFFF" stop-opacity="0.07"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0.12"/>
    </linearGradient>
    <linearGradient id="p31n-pcb" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#1D1E22"/>
      <stop offset="100%" stop-color="#0E0F11"/>
    </linearGradient>
    <linearGradient id="p31n-pcb-rim" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.24"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0.08"/>
    </linearGradient>
    <!-- Pure crisp neutral white Choc keycaps -->
    <linearGradient id="p31n-white-cap" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="72%" stop-color="#F7F7F8"/>
      <stop offset="100%" stop-color="#EAEAEF"/>
    </linearGradient>
    <linearGradient id="p31n-white-rim" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="1"/>
      <stop offset="100%" stop-color="#B0B2B8" stop-opacity="0.60"/>
    </linearGradient>
    <radialGradient id="p31n-white-dish" cx="50%" cy="46%" r="58%">
      <stop offset="0%" stop-color="#000000" stop-opacity="0.04"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="p31n-plate" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#292B31"/>
      <stop offset="50%" stop-color="#1B1C20"/>
      <stop offset="100%" stop-color="#131417"/>
    </linearGradient>
    <linearGradient id="p31n-black-cap" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#2E3036"/>
      <stop offset="100%" stop-color="#18191D"/>
    </linearGradient>
    <radialGradient id="p31n-black-dish" cx="50%" cy="48%" r="58%">
      <stop offset="0%" stop-color="#121316" stop-opacity="0.88"/>
      <stop offset="100%" stop-color="#24262C" stop-opacity="0.35"/>
    </radialGradient>
    <linearGradient id="p31n-black-rim" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.26"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0.55"/>
    </linearGradient>
    <!-- Dual-contrast translucent smoked-silver hand fill: readable over both #FFFFFF keys and #37393E desk mat -->
    <linearGradient id="p31n-hand-fill" x1="0.72" y1="0.06" x2="0.14" y2="0.96">
      <stop offset="0%" stop-color="#8A8E98" stop-opacity="0.38"/>
      <stop offset="46%" stop-color="#9BA0AA" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#AEB3BD" stop-opacity="0.12"/>
    </linearGradient>
    <linearGradient id="p31n-hand-dark-rim" x1="0.72" y1="0.06" x2="0.14" y2="0.96">
      <stop offset="0%" stop-color="#141518" stop-opacity="0.55"/>
      <stop offset="55%" stop-color="#141518" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="#141518" stop-opacity="0.08"/>
    </linearGradient>
    <linearGradient id="p31n-hand-light-rim" x1="0.72" y1="0.06" x2="0.14" y2="0.96">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.82"/>
      <stop offset="52%" stop-color="#FFFFFF" stop-opacity="0.48"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0.14"/>
    </linearGradient>
    <linearGradient id="p31n-crease-dark" x1="1" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#141518" stop-opacity="0.42"/>
      <stop offset="65%" stop-color="#141518" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#141518" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="p31n-crease-light" x1="1" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.62"/>
      <stop offset="65%" stop-color="#FFFFFF" stop-opacity="0.30"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    <filter id="p31n-board-shadow" x="-15%" y="-25%" width="130%" height="175%">
      <feDropShadow dx="0" dy="12" stdDeviation="12" flood-color="#000000" flood-opacity="0.52"/>
    </filter>
    <filter id="p31n-hand-shadow" x="-12%" y="-12%" width="128%" height="128%">
      <feDropShadow dx="0" dy="5" stdDeviation="5" flood-color="#000000" flood-opacity="0.32"/>
    </filter>
    <g id="p31n-left-hand">
      <!-- Outer soft dark halo stroke so fingers read crisply across pure #FFFFFF keycaps -->
      <path d="{left_hand_path}" fill="none" stroke="url(#p31n-hand-dark-rim)" stroke-width="3.8" stroke-linejoin="round" stroke-linecap="round"/>
      <!-- Translucent fill + crisp luminous inner silhouette edge -->
      <path d="{left_hand_path}" fill="url(#p31n-hand-fill)" stroke="url(#p31n-hand-light-rim)" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round"/>
      <!-- Softly fading inter-finger separation creases (pinky/ring, ring/middle, middle/index, index/thumb) -->
      <g fill="none" stroke-linecap="round">
        <path d="M 127 184 C 115 201, 104 221, 96 244" stroke="url(#p31n-crease-dark)" stroke-width="2.2"/>
        <path d="M 127 184 C 115 201, 104 221, 96 244" stroke="url(#p31n-crease-light)" stroke-width="1.1"/>

        <path d="M 167 175 C 151 197, 134 222, 121 250" stroke="url(#p31n-crease-dark)" stroke-width="2.2"/>
        <path d="M 167 175 C 151 197, 134 222, 121 250" stroke="url(#p31n-crease-light)" stroke-width="1.1"/>

        <path d="M 188 199 C 172 218, 157 238, 145 263" stroke="url(#p31n-crease-dark)" stroke-width="2.2"/>
        <path d="M 188 199 C 172 218, 157 238, 145 263" stroke="url(#p31n-crease-light)" stroke-width="1.1"/>

        <path d="M 187 265 C 175 280, 165 294, 157 312" stroke="url(#p31n-crease-dark)" stroke-width="2.0"/>
        <path d="M 187 265 C 175 280, 165 294, 157 312" stroke="url(#p31n-crease-light)" stroke-width="1.0"/>
      </g>
    </g>
  </defs>

  <path d="M179 24 H333 C398 24 434 24 461 51 C488 78 488 114 488 179 V333 C488 398 488 434 461 461 C434 488 398 488 333 488 H179 C114 488 78 488 51 461 C24 434 24 398 24 333 V179 C24 114 24 78 51 51 C78 24 114 24 179 24 Z" fill="url(#p31n-deskmat)"/>
  <g clip-path="url(#p31n-squircle-clip)">
    <text x="256" y="122" text-anchor="middle" class="mono" font-size="16" font-weight="600" letter-spacing="4.2" fill="#FFFFFF" fill-opacity="0.50">X.TIPS · P31N</text>

    <!-- Physical X.Tips P31n keyboard (exact 1u & 1.5u geometry, centered at y=256) -->
    <g filter="url(#p31n-board-shadow)">
      <rect x="{bx:.1f}" y="{by:.1f}" width="{pcb_w:.1f}" height="{pcb_h:.1f}" rx="10" fill="url(#p31n-pcb)"/>
      <rect x="{bx + 0.6:.2f}" y="{by + 0.6:.2f}" width="{pcb_w - 1.2:.2f}" height="{pcb_h - 1.2:.2f}" rx="9.4" fill="none" stroke="url(#p31n-pcb-rim)" stroke-width="1.2"/>
{keys_block}
    </g>

    <!-- Translucent symmetric left & right hands overlaid in natural typing posture (+28px to match y=256 center) -->
    <g filter="url(#p31n-hand-shadow)" transform="translate(0, 28)">
      <use href="#p31n-left-hand"/>
      <use href="#p31n-left-hand" transform="translate(512, 0) scale(-1, 1)"/>
    </g>
  </g>

  <path d="M179 25 H333 C397 25 433 25 460 52 C487 79 487 115 487 179 V333 C487 397 487 433 460 460 C433 487 397 487 333 487 H179 C115 487 79 487 52 460 C25 433 25 397 25 333 V179 C25 115 25 79 52 52 C79 25 115 25 179 25 Z" fill="none" stroke="url(#p31n-squircle-rim)" stroke-width="2"/>
</svg>
"""


def render_mini_mark_svg(x: int, y: int, fg: str) -> list[str]:
    """Tiny CrAnE keyboard silhouette reflecting the physical P31n: 3-row white key banks + dark center spine (28x16)."""
    return [
        f'  <g transform="translate({x}, {y})">',
        f'    <rect x="0.6" y="1.1" width="26.8" height="13.8" rx="3" fill="{fg}" opacity="0.10" stroke="{fg}" stroke-width="1.2" />',
        f'    <rect x="2.6" y="3.0" width="8.4" height="2.4" rx="0.8" fill="{fg}" opacity="0.42" />',
        f'    <rect x="2.6" y="6.8" width="8.4" height="2.4" rx="0.8" fill="{fg}" opacity="0.42" />',
        f'    <rect x="2.6" y="10.6" width="8.4" height="2.4" rx="0.8" fill="{fg}" opacity="0.42" />',
        f'    <rect x="17.0" y="3.0" width="8.4" height="2.4" rx="0.8" fill="{fg}" opacity="0.42" />',
        f'    <rect x="17.0" y="6.8" width="8.4" height="2.4" rx="0.8" fill="{fg}" opacity="0.42" />',
        f'    <rect x="17.0" y="10.6" width="8.4" height="2.4" rx="0.8" fill="{fg}" opacity="0.42" />',
        f'    <rect x="12.1" y="3.0" width="3.8" height="10.0" rx="0.9" fill="{fg}" />',
        "  </g>",
    ]


def render_board_svg(
    layer: dict,
    theme: dict,
    lang: str,
    chassis_x: int,
    chassis_y: int,
) -> tuple[list[str], int]:
    """Render a hardware-faithful X.Tips P31n chassis (width=800, slim matte-black PCB, rx=12)
    with exact 1u (64x64) and 1.5u (96x64) proportions, top USB-C port, and 4-screw X.Tips plate."""
    chassis_pad = 7
    key_w = 64
    key_h = 64     # Exact 1.0u square
    center_w = 96  # Exact 1.5u width
    gap = 5
    grid_w = 10 * key_w + center_w + 10 * gap  # 786
    grid_h = 3 * key_h + 2 * gap               # 202
    chassis_w = grid_w + chassis_pad * 2       # 800
    chassis_h = grid_h + chassis_pad * 2       # 216

    x0 = chassis_x + chassis_pad
    y0 = chassis_y + chassis_pad
    out: list[str] = []

    def col_x(col: int) -> tuple[int, int]:
        if col < 5:
            return x0 + col * (key_w + gap), key_w
        if col == 5:
            return x0 + 5 * (key_w + gap), center_w
        return x0 + 5 * (key_w + gap) + center_w + gap + (col - 6) * (key_w + gap), key_w

    bx, bw = col_x(5)
    bh = 2 * key_h + gap
    bcx = bx + bw / 2

    # Top-edge USB-C port notch peeking cleanly behind the center controller bay
    out.append(
        f'  <rect x="{bcx - 14:.1f}" y="{chassis_y - 2.2:.1f}" width="28" height="4.4" rx="2.2" '
        f'fill="{theme["usbc_bg"]}" stroke="{theme["usbc_bd"]}" stroke-width="0.9" />'
    )

    # Frameless slim matte-black PCB chassis (concentric: key rx=5 + inset 7 = rx 12)
    out.append(
        f'  <rect x="{chassis_x}" y="{chassis_y}" width="{chassis_w}" height="{chassis_h}" rx="12" '
        f'fill="{theme["pcb_bg"]}" stroke="{theme["pcb_bd"]}" stroke-width="1" />'
    )

    # Matte-black 1.5u x 2u X.Tips controller cover plate with 4 tiny corner screws
    out.append(
        f'  <rect x="{bx}" y="{y0}" width="{bw}" height="{bh}" rx="5" '
        f'fill="{theme["bridge_bg"]}" stroke="{theme["bridge_bd"]}" stroke-width="0.95" />'
    )
    screw_inset = 7.0
    for sx in (bx + screw_inset, bx + bw - screw_inset):
        for sy in (y0 + screw_inset, y0 + bh - screw_inset):
            out.append(
                f'  <circle cx="{sx:.1f}" cy="{sy:.1f}" r="2.3" fill="{theme["screw_core"]}" stroke="{theme["screw_ring"]}" stroke-width="0.85" />'
            )
            out.append(
                f'  <circle cx="{sx:.1f}" cy="{sy:.1f}" r="0.8" fill="{theme["screw_ring"]}" />'
            )

    out.append(
        f'  <text x="{bcx:.1f}" y="{y0 + bh * 0.24:.1f}" text-anchor="middle" dominant-baseline="middle" '
        f'font-size="9.5" font-weight="700" letter-spacing="0.2" fill="{theme["bridge_top"]}">X.Tips</text>'
    )
    out.append(
        f'  <text x="{bcx:.1f}" y="{y0 + bh * 0.54:.1f}" text-anchor="middle" dominant-baseline="middle" '
        f'font-size="{20 if key_h >= 52 else 18}" font-weight="700" class="mono" fill="{theme["bridge_main"]}">{esc(layer["id"])}</text>'
    )
    out.append(
        f'  <text x="{bcx:.1f}" y="{y0 + bh * 0.80:.1f}" text-anchor="middle" dominant-baseline="middle" '
        f'font-size="8.5" font-weight="600" letter-spacing="0.8" class="mono" fill="{theme["bridge_sub"]}">{esc(layer["tag"])}</text>'
    )

    slots = [
        (0, [0, 1, 2, 3, 4, None, 5, 6, 7, 8, 9]),
        (1, [10, 11, 12, 13, 14, None, 15, 16, 17, 18, 19]),
        (2, [20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30]),
    ]

    is_base = layer["index"] == 0
    trigs = set(layer["triggers"])
    hold_word = "按住" if lang == "zh" else "HOLD"

    for row_i, row_slots in slots:
        ry = y0 + row_i * (key_h + gap)
        for col_i, k_idx in enumerate(row_slots):
            if k_idx is None:
                continue
            kx, kw = col_x(col_i)
            key = layer["keys"][k_idx]
            kind = key["kind"]
            is_trig = (not is_base) and (k_idx in trigs)
            is_danger = bool(key.get("danger"))
            is_center_mo = is_base and k_idx == 25

            stroke_dash = ""
            stroke_w = "0.9"
            if is_trig:
                bg = theme["trig_bg"]
                bd = theme["trig_bd"]
                fg = theme["trig_fg"]
                sub_fill = theme["trig_sub"]
                stroke_w = "1.6"
            elif is_center_mo:
                # Physical matte-black sculpted 1.5u center keycap on default layer
                bg = theme["center_mo_bg"]
                bd = theme["center_mo_bd"]
                fg = theme["center_mo_fg"]
                sub_fill = theme["center_mo_sub"]
                stroke_w = "1.0"
            elif kind == "none":
                bg = theme["none_bg"]
                bd = theme["none_bd"]
                fg = theme["none_dot"]
                sub_fill = theme["none_dot"]
                stroke_dash = ' stroke-dasharray="3 2.5"'
                stroke_w = "0.8"
            elif is_danger:
                bg = theme["warn_bg"]
                bd = theme["warn_bd"]
                fg = theme["warn_ink"]
                sub_fill = theme["warn_ink"]
                stroke_w = "1.05"
            elif kind == "tog":
                bg = theme["lock_bg"]
                bd = theme["lock_bd"]
                fg = theme["lock_ink"]
                sub_fill = theme["lock_ink"]
                stroke_w = "1.05"
            elif kind in ("layer", "macro"):
                bg = theme["key_layer_bg"]
                bd = theme["key_layer_bd"]
                fg = theme["key_fg"]
                sub_fill = theme["key_layer_sub"]
                stroke_w = "0.95"
            else:
                bg = theme["key_bg"]
                bd = theme["key_bd"]
                fg = theme["key_fg"]
                sub_fill = theme["key_sub"]

            out.append(
                f'  <rect x="{kx}" y="{ry}" width="{kw}" height="{key_h}" rx="5" '
                f'fill="{bg}" stroke="{bd}" stroke-width="{stroke_w}"{stroke_dash} />'
            )

            # Subtle inner sculpted bevel on the physical 1.5u center keycap
            if k_idx == 25 and not is_trig and kind != "none":
                out.append(
                    f'  <rect x="{kx + 4}" y="{ry + 4}" width="{kw - 8}" height="{key_h - 8}" rx="4" '
                    f'fill="none" stroke="{bd}" stroke-opacity="0.35" stroke-width="0.7" />'
                )

            tap = key["tap"][lang]
            sub = key["sub"][lang]
            if is_trig and kind == "none":
                tap = hold_word
                sub = ""
            elif is_trig:
                sub = hold_word

            cx = kx + kw / 2
            if kind == "none" and not is_trig:
                out.append(
                    f'  <text x="{cx:.1f}" y="{ry + key_h / 2 + 0.5:.1f}" text-anchor="middle" dominant-baseline="middle" '
                    f'font-size="13" font-weight="500" class="mono" fill="{theme["none_dot"]}">·</text>'
                )
                continue

            tap_mono = is_ascii_only(tap) and len(tap) <= 5
            tap_cls = ' class="mono"' if tap_mono else ""
            if len(tap) >= 5:
                tap_size = 11.5
            elif len(tap) == 4:
                tap_size = 12.5
            elif len(tap) == 1 and tap_mono:
                tap_size = 14.5
            else:
                tap_size = 13.5

            if sub:
                tap_y = ry + key_h * 0.41
                sub_y = ry + key_h * 0.77
                sub_mono = is_ascii_only(sub)
                sub_cls = ' class="mono"' if sub_mono else ""
                sub_weight = "700" if (kind in ("layer", "tog") or is_trig or is_center_mo) else "500"
                sub_size = 10 if sub_mono else 10.5
                out.append(
                    f'  <text x="{cx:.1f}" y="{tap_y:.1f}" text-anchor="middle" dominant-baseline="middle" '
                    f'font-size="{tap_size}" font-weight="600"{tap_cls} fill="{fg}">{esc(tap)}</text>'
                )
                out.append(
                    f'  <text x="{cx:.1f}" y="{sub_y:.1f}" text-anchor="middle" dominant-baseline="middle" '
                    f'font-size="{sub_size}" font-weight="{sub_weight}"{sub_cls} fill="{sub_fill}">{esc(sub)}</text>'
                )
            elif tap:
                out.append(
                    f'  <text x="{cx:.1f}" y="{ry + key_h / 2 + 0.5:.1f}" text-anchor="middle" dominant-baseline="middle" '
                    f'font-size="{tap_size}" font-weight="600"{tap_cls} fill="{fg}">{esc(tap)}</text>'
                )

    return out, chassis_h


def render_overview_svg(data: dict, theme_name: str, lang: str = "zh") -> str:
    t = THEMES[theme_name]
    width = 860
    pad_x = 30
    board_y = 68
    chassis_h = 3 * 64 + 2 * 5 + 14  # 216 (exact 1u=64x64, 1.5u=96x64)
    divider_y = board_y + chassis_h + 22
    combo_header_y = divider_y + 26
    pills_y = combo_header_y + 18

    combos = data["combos"]
    cols = 4
    pill_gap = 8
    pill_w = (width - 2 * pad_x - (cols - 1) * pill_gap) / cols  # 194.0 exact
    pill_h = 32
    total_slots = max(len(combos), ((len(combos) + cols - 1) // cols) * cols)
    rows = total_slots // cols
    height = int(pills_y + rows * (pill_h + pill_gap) - pill_gap + 24)

    l0 = data["layers"][0]
    pat_id = f"crane-dots-{theme_name}-{lang}"
    clip_id = f"sheet-clip-{theme_name}-{lang}"
    timing_text = f'MT/LT {data["tappingTermMs"]}ms · Combo {data["comboTimeoutMs"]}ms'

    combo_title = (
        f"对称并击 · Combos（{len(combos)} 组，仅 L0 生效）"
        if lang == "zh"
        else f"Symmetric Combos · {len(combos)} Pairs (L0 only)"
    )
    combo_hint = (
        f'{data["comboTimeoutMs"]}ms 内同时按下左右对称键'
        if lang == "zh"
        else f'Press mirror-symmetric keys within {data["comboTimeoutMs"]}ms'
    )
    summary_slot_text = f'{len(combos)} 组镜像 · {data["comboTimeoutMs"]}ms' if lang == "zh" else f'{len(combos)} PAIRS · {data["comboTimeoutMs"]}ms'

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        "  <defs>",
        f'    <pattern id="{pat_id}" width="28" height="28" patternUnits="userSpaceOnUse">',
        f'      <circle cx="14" cy="14" r="0.85" fill="{t["dot"]}" fill-opacity="{t["dot_opacity"]}" />',
        "    </pattern>",
        f'    <clipPath id="{clip_id}">',
        f'      <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="14" />',
        "    </clipPath>",
        "  </defs>",
        f'  <style>text {{ font-family: {FONT_SANS}; }} .mono {{ font-family: {FONT_MONO}; }}</style>',
        f'  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="14" fill="{t["canvas"]}" />',
        f'  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" fill="url(#{pat_id})" clip-path="url(#{clip_id})" />',
        f'  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="14" fill="none" stroke="{t["line"]}" stroke-width="1" />',
    ]

    # Header: mini wireframe mark + title + subtitle + right-aligned mono spec pill
    lines.extend(render_mini_mark_svg(pad_x, 20, t["ink_primary"]))
    lines.append(
        f'  <text x="{pad_x + 36}" y="28.5" dominant-baseline="middle" font-size="14.5" font-weight="700" fill="{t["ink_primary"]}">{esc(l0["title"][lang])}</text>'
    )
    lines.append(
        f'  <text x="{pad_x}" y="51" font-size="11.5" fill="{t["ink_secondary"]}">{esc(l0["trigger"][lang])}</text>'
    )
    pill_spec_w = 212
    lines.append(
        f'  <rect x="{width - pad_x - pill_spec_w}" y="17" width="{pill_spec_w}" height="24" rx="6" '
        f'fill="{t["surface_raised"]}" stroke="{t["line"]}" stroke-width="0.9" />'
    )
    lines.append(
        f'  <text x="{width - pad_x - pill_spec_w / 2:.1f}" y="29.5" text-anchor="middle" dominant-baseline="middle" '
        f'font-size="10.5" font-weight="600" class="mono" fill="{t["ink_secondary"]}">{esc(timing_text)}</text>'
    )

    board_svg, _ = render_board_svg(l0, t, lang, pad_x, board_y)
    lines.extend(board_svg)

    lines.append(
        f'  <line x1="{pad_x}" y1="{divider_y}" x2="{width - pad_x}" y2="{divider_y}" stroke="{t["divider"]}" stroke-width="1" />'
    )
    lines.append(
        f'  <text x="{pad_x}" y="{combo_header_y}" font-size="13.5" font-weight="700" fill="{t["ink_primary"]}">{esc(combo_title)}</text>'
    )
    lines.append(
        f'  <text x="{width - pad_x}" y="{combo_header_y}" text-anchor="end" font-size="11.5" fill="{t["ink_secondary"]}">{esc(combo_hint)}</text>'
    )

    for idx, c in enumerate(combos):
        r, col = divmod(idx, cols)
        px = pad_x + col * (pill_w + pill_gap)
        py = pills_y + r * (pill_h + pill_gap)
        badge_w = 56
        # Concentric combo card: inner badge rx=4 + inset 4 = outer card rx=8
        lines.append(
            f'  <rect x="{px:.1f}" y="{py:.1f}" width="{pill_w:.1f}" height="{pill_h}" rx="8" '
            f'fill="{t["surface_raised"]}" stroke="{t["line"]}" stroke-width="0.9" />'
        )
        lines.append(
            f'  <rect x="{px + 4:.1f}" y="{py + 4:.1f}" width="{badge_w}" height="{pill_h - 8}" rx="4" '
            f'fill="{t["active_fill"]}" />'
        )
        lines.append(
            f'  <text x="{px + 4 + badge_w / 2:.1f}" y="{py + pill_h / 2 + 0.5:.1f}" text-anchor="middle" '
            f'dominant-baseline="middle" font-size="11" font-weight="700" class="mono" fill="{t["active_ink"]}">{esc(c["pair"])}</text>'
        )
        label_txt = c["label"][lang]
        label_cls = ' class="mono"' if is_ascii_only(label_txt) and len(label_txt) <= 8 else ""
        lines.append(
            f'  <text x="{px + badge_w + 13:.1f}" y="{py + pill_h / 2 + 0.5:.1f}" dominant-baseline="middle" '
            f'font-size="11.5" font-weight="500"{label_cls} fill="{t["ink_primary"]}">{esc(label_txt)}</text>'
        )
        if c.get("pairMacro"):
            lines.append(
                f'  <text x="{px + pill_w - 9:.1f}" y="{py + pill_h / 2 + 0.5:.1f}" text-anchor="end" dominant-baseline="middle" '
                f'font-size="10" font-weight="600" class="mono" fill="{t["ink_muted"]}">↔</text>'
            )

    # Fill trailing empty slot(s) with a quiet recessed summary cell so the 4-col grid closes cleanly
    if len(combos) < total_slots:
        r, col = divmod(len(combos), cols)
        px = pad_x + col * (pill_w + pill_gap)
        py = pills_y + r * (pill_h + pill_gap)
        rem_cols = cols - col
        span_w = rem_cols * pill_w + (rem_cols - 1) * pill_gap
        lines.append(
            f'  <rect x="{px:.1f}" y="{py:.1f}" width="{span_w:.1f}" height="{pill_h}" rx="8" '
            f'fill="{t["slot_bg"]}" stroke="{t["slot_bd"]}" stroke-width="0.85" stroke-dasharray="3 2.5" />'
        )
        lines.append(
            f'  <text x="{px + span_w / 2:.1f}" y="{py + pill_h / 2 + 0.5:.1f}" text-anchor="middle" dominant-baseline="middle" '
            f'font-size="10.5" font-weight="600" class="mono" fill="{t["ink_muted"]}">{esc(summary_slot_text)}</text>'
        )

    lines.append("</svg>\n")
    return "\n".join(lines)


def render_layers_svg(data: dict, theme_name: str, lang: str = "zh") -> str:
    t = THEMES[theme_name]
    width = 860
    pad_x = 30
    chassis_h = 3 * 64 + 2 * 5 + 14  # 216 (exact 1u=64x64, 1.5u=96x64)
    header_h = 46
    block_gap = 28

    fn_layers = data["layers"][1:]
    height = 24 + len(fn_layers) * (header_h + chassis_h) + (len(fn_layers) - 1) * block_gap + 24

    pat_id = f"crane-dots-layers-{theme_name}-{lang}"
    clip_id = f"layers-clip-{theme_name}-{lang}"

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        "  <defs>",
        f'    <pattern id="{pat_id}" width="28" height="28" patternUnits="userSpaceOnUse">',
        f'      <circle cx="14" cy="14" r="0.85" fill="{t["dot"]}" fill-opacity="{t["dot_opacity"]}" />',
        "    </pattern>",
        f'    <clipPath id="{clip_id}">',
        f'      <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="14" />',
        "    </clipPath>",
        "  </defs>",
        f'  <style>text {{ font-family: {FONT_SANS}; }} .mono {{ font-family: {FONT_MONO}; }}</style>',
        f'  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="14" fill="{t["canvas"]}" />',
        f'  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" fill="url(#{pat_id})" clip-path="url(#{clip_id})" />',
        f'  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="14" fill="none" stroke="{t["line"]}" stroke-width="1" />',
    ]

    y = 24
    for i, layer in enumerate(fn_layers):
        if i > 0:
            div_y = y - block_gap // 2
            lines.append(
                f'  <line x1="{pad_x}" y1="{div_y}" x2="{width - pad_x}" y2="{div_y}" stroke="{t["divider"]}" stroke-width="1" />'
            )

        # Inverted mono layer badge (L1..L8) + title + trigger + right hint
        lines.append(
            f'  <rect x="{pad_x}" y="{y + 2}" width="28" height="18" rx="4" fill="{t["active_fill"]}" />'
        )
        lines.append(
            f'  <text x="{pad_x + 14}" y="{y + 11.5}" text-anchor="middle" dominant-baseline="middle" '
            f'font-size="10.5" font-weight="700" class="mono" fill="{t["active_ink"]}">{esc(layer["id"])}</text>'
        )
        title_clean = layer["title"][lang].split("·", 1)[-1].strip()
        lines.append(
            f'  <text x="{pad_x + 36}" y="{y + 12}" dominant-baseline="middle" font-size="13.5" font-weight="700" fill="{t["ink_primary"]}">{esc(title_clean)}</text>'
        )
        lines.append(
            f'  <text x="{pad_x}" y="{y + 32}" font-size="11.5" fill="{t["ink_secondary"]}">{esc(layer["trigger"][lang])}</text>'
        )
        lines.append(
            f'  <text x="{width - pad_x}" y="{y + 12}" text-anchor="end" dominant-baseline="middle" font-size="11" fill="{t["ink_muted"]}">{esc(layer["hint"][lang])}</text>'
        )

        board_svg, _ = render_board_svg(layer, t, lang, pad_x, y + header_h)
        lines.extend(board_svg)
        y += header_h + chassis_h + block_gap

    lines.append("</svg>\n")
    return "\n".join(lines)


def render_interactive_html(data: dict) -> str:
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <title>X.Tips P31n · Keymap</title>
  <link rel="icon" type="image/svg+xml" href="p31n-icon.svg" />
  <style>
    :root {{
      color-scheme: light dark;
      /* CrAnE Paper & Ink — Light Palette + Physical X.Tips P31n Hardware */
      --canvas: #EEEEEE;
      --dot: rgba(23, 23, 23, 0.06);
      --surface: #E4E4E4;
      --surface-raised: #F5F5F5;
      --surface-hover: #DCDCDC;
      --slot-bg: #EAEAEA;
      --slot-bd: #CCCCCC;
      --line: #CCCCCC;
      --line-strong: #AAAAAA;
      --divider: #D6D6D6;
      --ink-primary: #171717;
      --ink-secondary: #666666;
      --ink-muted: #888888;
      --active-fill: #171717;
      --active-ink: #EEEEEE;
      --active-sub: rgba(238, 238, 238, 0.68);
      /* Physical P31n slim black PCB + 30 pure-white 1u Choc keys + black 4-screw 1.5u center spine */
      --pcb-bg: #18191C;
      --pcb-bd: #0E0F11;
      --usbc-bg: #2B2D33;
      --usbc-bd: #474A54;
      --bridge-bg: #1E2025;
      --bridge-bd: #343740;
      --bridge-top: #C8CBD2;
      --bridge-main: #FFFFFF;
      --bridge-sub: #8D919B;
      --screw-ring: #4A4D56;
      --screw-core: #121316;
      --key-bg: #FFFFFF;
      --key-bd: #D8D8D8;
      --key-fg: #171717;
      --key-sub: #666666;
      --key-hover-bd: #FFFFFF;
      --key-layer-bg: #EFEFEF;
      --key-layer-bd: #CCCCCC;
      --key-layer-sub: #171717;
      --center-mo-bg: #202227;
      --center-mo-bd: #3D404A;
      --center-mo-fg: #FFFFFF;
      --center-mo-sub: #A2A6B0;
      --none-bg: #222429;
      --none-bd: #353841;
      --none-dot: #4E525E;
      --trig-bg: #101114;
      --trig-bd: #FFFFFF;
      --trig-fg: #FFFFFF;
      --trig-sub: #B8BBC2;
      --combo-peer-bg: #DFDFDF;
      --combo-peer-bd: #BDBDBD;
      --combo-peer-fg: #262626;
      --combo-peer-sub: #5E5E5E;
      /* Restrained micro-signals (strictly danger & lock) */
      --warn-bg: #2B1F16;
      --warn-bd: #B97E4B;
      --warn-ink: #E8B07B;
      --lock-bg: #1B252E;
      --lock-bd: #6D92AF;
      --lock-ink: #CBE2F2;
      --arc-stroke: #FFFFFF;
      --arc-halo: rgba(14, 15, 18, 0.88);
      --chassis-shadow: 0 12px 28px rgba(0, 0, 0, 0.22), 0 2px 5px rgba(0, 0, 0, 0.16);
      --vw: 100vw;
      --vh: 100dvh;
    }}
    @media (prefers-color-scheme: dark) {{
      :root:not([data-theme="light"]) {{
        --canvas: #161616;
        --dot: rgba(238, 238, 238, 0.055);
        --surface: #1E1E1E;
        --surface-raised: #262626;
        --surface-hover: #2C2C2C;
        --slot-bg: #191919;
        --slot-bd: #2F2F2F;
        --line: #2F2F2F;
        --line-strong: #4F4F4F;
        --divider: #282828;
        --ink-primary: #EEEEEE;
        --ink-secondary: #9E9E9E;
        --ink-muted: #6B6B6B;
        --active-fill: #EEEEEE;
        --active-ink: #171717;
        --active-sub: rgba(23, 23, 23, 0.65);
        --pcb-bg: #0C0D0F;
        --pcb-bd: #31333A;
        --usbc-bg: #22242A;
        --usbc-bd: #484B55;
        --bridge-bg: #15171B;
        --bridge-bd: #31343D;
        --bridge-top: #A0A4AE;
        --bridge-main: #EEEEEE;
        --bridge-sub: #777B85;
        --screw-ring: #4A4E58;
        --screw-core: #0D0E10;
        --key-bg: #282A2F;
        --key-bd: #3D4048;
        --key-fg: #EEEEEE;
        --key-sub: #9C9FA8;
        --key-hover-bd: #EEEEEE;
        --key-layer-bg: #212328;
        --key-layer-bd: #454852;
        --key-layer-sub: #EEEEEE;
        --center-mo-bg: #141519;
        --center-mo-bd: #434752;
        --center-mo-fg: #EEEEEE;
        --center-mo-sub: #9A9EA8;
        --none-bg: #131418;
        --none-bd: #272930;
        --none-dot: #424650;
        --trig-bg: #EEEEEE;
        --trig-bd: #EEEEEE;
        --trig-fg: #171717;
        --trig-sub: #555555;
        --combo-peer-bg: #25272C;
        --combo-peer-bd: #3B3E47;
        --combo-peer-fg: #DCDCE0;
        --combo-peer-sub: #8A8E98;
        --warn-bg: #291E15;
        --warn-bd: #9E6E44;
        --warn-ink: #DDA26C;
        --lock-bg: #17222B;
        --lock-bd: #5D819C;
        --lock-ink: #A6CDE8;
        --arc-stroke: #EEEEEE;
        --arc-halo: rgba(12, 13, 15, 0.90);
        --chassis-shadow: 0 14px 36px rgba(0, 0, 0, 0.48), 0 1px 3px rgba(0, 0, 0, 0.34);
      }}
    }}
    :root[data-theme="dark"] {{
      --canvas: #161616;
      --dot: rgba(238, 238, 238, 0.055);
      --surface: #1E1E1E;
      --surface-raised: #262626;
      --surface-hover: #2C2C2C;
      --slot-bg: #191919;
      --slot-bd: #2F2F2F;
      --line: #2F2F2F;
      --line-strong: #4F4F4F;
      --divider: #282828;
      --ink-primary: #EEEEEE;
      --ink-secondary: #9E9E9E;
      --ink-muted: #6B6B6B;
      --active-fill: #EEEEEE;
      --active-ink: #171717;
      --active-sub: rgba(23, 23, 23, 0.65);
      --pcb-bg: #0C0D0F;
      --pcb-bd: #31333A;
      --usbc-bg: #22242A;
      --usbc-bd: #484B55;
      --bridge-bg: #15171B;
      --bridge-bd: #31343D;
      --bridge-top: #A0A4AE;
      --bridge-main: #EEEEEE;
      --bridge-sub: #777B85;
      --screw-ring: #4A4E58;
      --screw-core: #0D0E10;
      --key-bg: #282A2F;
      --key-bd: #3D4048;
      --key-fg: #EEEEEE;
      --key-sub: #9C9FA8;
      --key-hover-bd: #EEEEEE;
      --key-layer-bg: #212328;
      --key-layer-bd: #454852;
      --key-layer-sub: #EEEEEE;
      --center-mo-bg: #141519;
      --center-mo-bd: #434752;
      --center-mo-fg: #EEEEEE;
      --center-mo-sub: #9A9EA8;
      --none-bg: #131418;
      --none-bd: #272930;
      --none-dot: #424650;
      --trig-bg: #EEEEEE;
      --trig-bd: #EEEEEE;
      --trig-fg: #171717;
      --trig-sub: #555555;
      --combo-peer-bg: #25272C;
      --combo-peer-bd: #3B3E47;
      --combo-peer-fg: #DCDCE0;
      --combo-peer-sub: #8A8E98;
      --warn-bg: #291E15;
      --warn-bd: #9E6E44;
      --warn-ink: #DDA26C;
      --lock-bg: #17222B;
      --lock-bd: #5D819C;
      --lock-ink: #A6CDE8;
      --arc-stroke: #EEEEEE;
      --arc-halo: rgba(12, 13, 15, 0.90);
      --chassis-shadow: 0 14px 36px rgba(0, 0, 0, 0.48), 0 1px 3px rgba(0, 0, 0, 0.34);
    }}

    * {{ box-sizing: border-box; -webkit-tap-highlight-color: transparent; }}
    html, body {{
      margin: 0;
      padding: 0;
      width: 100%;
      max-width: 100%;
      overflow-x: hidden;
      background-color: var(--canvas);
      background-image: radial-gradient(var(--dot) 1px, transparent 1px);
      background-size: 28px 28px;
      color: var(--ink-primary);
      font-family: {FONT_SANS};
      font-size: 13px;
      line-height: 1.5;
      -webkit-font-smoothing: antialiased;
    }}
    .mono {{ font-family: {FONT_MONO}; font-variant-numeric: tabular-nums; }}

    .app-shell {{
      width: 100%;
      max-width: 100%;
      min-height: 100dvh;
      overflow-x: hidden;
      background-color: var(--canvas);
      background-image: radial-gradient(var(--dot) 1px, transparent 1px);
      background-size: 28px 28px;
    }}
    .wrap {{
      width: 100%;
      max-width: 960px;
      margin: 0 auto;
      padding: max(24px, env(safe-area-inset-top)) max(20px, env(safe-area-inset-right)) max(32px, env(safe-area-inset-bottom)) max(20px, env(safe-area-inset-left));
    }}

    /* Header */
    header {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 16px;
    }}
    .brand {{
      display: flex;
      align-items: center;
      gap: 10px;
      flex: 1 1 auto;
      min-width: 0;
    }}
    .brand-mark {{
      width: 34px;
      height: 24px;
      flex: 0 0 auto;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      color: var(--ink-primary);
    }}
    .title-group {{ min-width: 0; }}
    .title-row {{
      display: flex;
      align-items: center;
      gap: 8px;
      min-width: 0;
    }}
    h1 {{
      margin: 0;
      font-size: 16px;
      font-weight: 700;
      letter-spacing: -0.01em;
      line-height: 1.2;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }}
    .spec-badge {{
      display: inline-flex;
      align-items: center;
      padding: 2px 6px;
      border-radius: 4px;
      background: var(--surface);
      border: 1px solid var(--line);
      color: var(--ink-secondary);
      font-size: 10px;
      font-weight: 600;
      letter-spacing: 0.04em;
      white-space: nowrap;
    }}
    .subtitle {{
      color: var(--ink-secondary);
      font-size: 11.5px;
      margin-top: 2px;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }}

    .header-actions {{
      display: flex;
      align-items: center;
      gap: 6px;
      flex: 0 0 auto;
    }}
    .icon-btn {{
      appearance: none;
      height: 30px;
      min-width: 30px;
      padding: 0 8px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 4px;
      border: 1px solid var(--line);
      background: var(--surface-raised);
      color: var(--ink-primary);
      border-radius: 6px;
      font-size: 11px;
      font-weight: 600;
      cursor: pointer;
      text-decoration: none;
      touch-action: manipulation;
      transition: border-color 120ms ease, background-color 120ms ease, color 120ms ease;
    }}
    .icon-btn.square {{ width: 30px; padding: 0; }}
    @media (hover: hover) {{
      .icon-btn:hover {{
        background: var(--surface-hover);
        border-color: var(--line-strong);
      }}
    }}
    .icon-btn:active {{ transform: translateY(0.5px); }}
    .icon-btn.active {{
      background: var(--active-fill);
      border-color: var(--active-fill);
      color: var(--active-ink);
    }}
    .icon-btn svg {{
      width: 15px;
      height: 15px;
      display: block;
    }}

    /* CrAnE Concentric Segmented Tab Strip (outer=10, inset=4, inner=6) */
    .tabs-shell {{
      display: flex;
      align-items: center;
      padding: 4px;
      border-radius: 10px;
      background: var(--surface);
      border: 1px solid var(--line);
      margin-bottom: 14px;
      overflow-x: auto;
      -webkit-overflow-scrolling: touch;
      scrollbar-width: none;
    }}
    .tabs-shell::-webkit-scrollbar {{ display: none; }}
    .tabs {{
      display: flex;
      align-items: center;
      gap: 3px;
      white-space: nowrap;
      width: max-content;
      min-width: 100%;
    }}
    .tab-spacer {{
      flex: 1 1 auto;
      min-width: 4px;
    }}
    .tab-sep {{
      width: 1px;
      height: 14px;
      background: var(--line-strong);
      margin: 0 4px;
      flex: 0 0 auto;
      opacity: 0.6;
    }}
    .tab {{
      appearance: none;
      border: none;
      background: transparent;
      color: var(--ink-secondary);
      border-radius: 6px;
      padding: 5px 9px;
      font-size: 11.5px;
      font-weight: 500;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 5px;
      flex: 0 0 auto;
      touch-action: manipulation;
      transition: background-color 110ms ease, color 110ms ease;
    }}
    .tab .tab-code {{
      font-family: {FONT_MONO};
      font-size: 10.5px;
      font-weight: 600;
      opacity: 0.78;
    }}
    @media (hover: hover) {{
      .tab:hover {{
        color: var(--ink-primary);
        background: var(--surface-hover);
      }}
    }}
    .tab.active {{
      background: var(--active-fill);
      color: var(--active-ink);
      font-weight: 600;
    }}
    .tab.active .tab-code {{
      opacity: 0.88;
    }}

    /* Layer Metadata Bar */
    .meta {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 6px 12px;
      margin-bottom: 12px;
      font-size: 12px;
    }}
    .meta-main {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
    }}
    .meta-badge {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-width: 30px;
      height: 20px;
      padding: 0 6px;
      border-radius: 4px;
      background: var(--active-fill);
      color: var(--active-ink);
      font-family: {FONT_MONO};
      font-size: 10.5px;
      font-weight: 700;
      letter-spacing: 0.03em;
    }}
    .meta-title {{ font-weight: 700; font-size: 14px; color: var(--ink-primary); }}
    .meta-muted {{ color: var(--ink-secondary); font-size: 12px; }}

    /* Physical X.Tips P31n Slim Matte-Black PCB Chassis (keycap rx=5 + inset 8 = rx 13) */
    .board-scroll {{
      width: 100%;
      max-width: 100%;
      min-width: 0;
      overflow-x: auto;
      -webkit-overflow-scrolling: touch;
      padding: 5px 0 8px;
      scrollbar-width: thin;
      scrollbar-color: var(--line-strong) transparent;
    }}
    .board-scroll::-webkit-scrollbar {{ height: 4px; }}
    .board-scroll::-webkit-scrollbar-track {{ background: transparent; }}
    .board-scroll::-webkit-scrollbar-thumb {{ background: var(--line-strong); border-radius: 9999px; }}

    .kb-chassis {{
      position: relative;
      padding: 7px;
      border-radius: 12px;
      background: var(--pcb-bg);
      border: 1px solid var(--pcb-bd);
      box-shadow: var(--chassis-shadow);
      min-width: 740px;
    }}
    .kb-chassis::before {{
      content: "";
      position: absolute;
      top: -3px;
      left: 50%;
      transform: translateX(-50%);
      width: 30px;
      height: 4px;
      border-radius: 2px;
      background: var(--usbc-bg);
      border: 1px solid var(--usbc-bd);
      pointer-events: none;
    }}
    .kb-grid {{
      position: relative;
      z-index: 1;
      display: grid;
      grid-template-columns: repeat(5, minmax(0, 1fr)) minmax(0, 1.5fr) repeat(5, minmax(0, 1fr));
      grid-template-rows: repeat(3, auto);
      gap: 5px;
    }}
    .combo-arcs {{
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      pointer-events: none;
      z-index: 2;
      overflow: visible;
    }}

    /* Central 1.5u x 2u Matte-Black X.Tips Controller Plate with 4 Corner Screws */
    .kb-bridge {{
      position: relative;
      grid-column: 6;
      grid-row: 1 / span 2;
      border-radius: 5px;
      background: var(--bridge-bg);
      border: 1px solid var(--bridge-bd);
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: space-between;
      padding: 12px 6px 10px;
      user-select: none;
      overflow: hidden;
    }}
    .kb-screw {{
      position: absolute;
      width: 5px;
      height: 5px;
      border-radius: 50%;
      background: var(--screw-core);
      border: 1px solid var(--screw-ring);
      pointer-events: none;
    }}
    .kb-screw.tl {{ top: 5px; left: 5px; }}
    .kb-screw.tr {{ top: 5px; right: 5px; }}
    .kb-screw.bl {{ bottom: 5px; left: 5px; }}
    .kb-screw.br {{ bottom: 5px; right: 5px; }}
    .bridge-top {{
      font-family: {FONT_SANS};
      font-size: 9.5px;
      font-weight: 700;
      letter-spacing: 0.02em;
      color: var(--bridge-top);
    }}
    .bridge-main {{
      font-family: {FONT_MONO};
      font-size: 20px;
      font-weight: 700;
      line-height: 1.1;
      color: var(--bridge-main);
      text-align: center;
      max-width: 100%;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }}
    .bridge-main.compact {{ font-size: 13px; font-family: {FONT_SANS}; }}
    .bridge-sub {{
      font-family: {FONT_MONO};
      font-size: 8.5px;
      font-weight: 600;
      letter-spacing: 0.08em;
      color: var(--bridge-sub);
      text-align: center;
      max-width: 100%;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }}

    /* Physical Hardware Keycap Tiles (exact 1u square & 1.5u center ratio) */
    .keycap {{
      position: relative;
      appearance: none;
      width: 100%;
      aspect-ratio: 1 / 1;
      border-radius: 5px;
      border: 1px solid var(--key-bd);
      background: var(--key-bg);
      color: var(--key-fg);
      padding: 4px;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 2px;
      cursor: pointer;
      user-select: none;
      touch-action: manipulation;
      transition: border-color 110ms ease, background-color 110ms ease, color 110ms ease, transform 70ms ease;
    }}
    .keycap.is-center-key {{
      aspect-ratio: 3 / 2;
      height: 100%;
    }}
    @media (hover: hover) {{
      .keycap:hover {{
        border-color: var(--key-hover-bd);
      }}
    }}
    .keycap:active {{ transform: translateY(1px); }}

    .keycap.is-none {{
      background: var(--none-bg);
      border-color: var(--none-bd);
      border-style: dashed;
      color: var(--none-dot);
    }}
    .keycap.is-layer,
    .keycap.is-macro {{
      background: var(--key-layer-bg);
      border-color: var(--key-layer-bd);
    }}
    .keycap.is-center-mo {{
      background: var(--center-mo-bg);
      border-color: var(--center-mo-bd);
      color: var(--center-mo-fg);
      box-shadow: inset 0 0 0 3px rgba(255, 255, 255, 0.03);
    }}
    .keycap.is-tog {{
      background: var(--lock-bg);
      border-color: var(--lock-bd);
      color: var(--lock-ink);
      box-shadow: inset 0 0 0 3px rgba(109, 146, 175, 0.08);
    }}
    .keycap.is-danger {{
      background: var(--warn-bg);
      border-color: var(--warn-bd);
      color: var(--warn-ink);
    }}
    .keycap.is-trigger {{
      background: var(--trig-bg);
      border-color: var(--trig-bd);
      border-width: 1.6px;
      border-style: solid;
      color: var(--trig-fg);
    }}
    .keycap.is-combo-peer {{
      background: var(--combo-peer-bg);
      border-color: var(--combo-peer-bd);
      color: var(--combo-peer-fg);
    }}
    @media (hover: hover) {{
      .keycap.is-combo-peer:hover {{
        border-color: var(--key-hover-bd);
        background: var(--key-bg);
        color: var(--key-fg);
      }}
    }}
    .keycap.is-combo-hit {{
      background: var(--trig-bg);
      border-color: var(--trig-bd);
      border-width: 1.6px;
      border-style: solid;
      color: var(--trig-fg);
    }}
    .keycap.is-selected:not(.is-trigger):not(.is-combo-hit) {{
      border-color: var(--key-hover-bd);
      box-shadow: inset 0 0 0 1px var(--key-hover-bd);
    }}

    .k-top {{
      font-size: 13.5px;
      font-weight: 600;
      line-height: 1.15;
    }}
    .k-top.mono-glyph {{
      font-family: {FONT_MONO};
      font-size: 14.5px;
    }}
    .k-top.compact {{ font-size: 11.5px; }}
    .k-sub {{
      font-size: 10.5px;
      font-weight: 500;
      color: var(--key-sub);
      line-height: 1.1;
    }}
    .k-sub.mono-sub {{ font-family: {FONT_MONO}; font-size: 10px; }}
    .keycap.is-layer .k-sub.accent {{ color: var(--key-layer-sub); font-weight: 700; }}
    .keycap.is-center-mo .k-sub {{ color: var(--center-mo-sub); font-weight: 600; }}
    .keycap.is-combo-peer .k-sub {{ color: var(--combo-peer-sub); }}
    .keycap.is-tog .k-sub {{ color: var(--lock-ink); font-weight: 600; }}
    .keycap.is-danger .k-sub {{ color: var(--warn-ink); font-weight: 600; }}
    .keycap.is-trigger .k-sub,
    .keycap.is-combo-hit .k-sub {{ color: var(--trig-sub); font-weight: 600; }}

    .k-corner {{
      position: absolute;
      top: 3px;
      right: 5px;
      font-family: {FONT_MONO};
      font-size: 9px;
      font-weight: 600;
      color: var(--key-sub);
      line-height: 1;
    }}
    .keycap.is-combo-hit .k-corner,
    .keycap.is-trigger .k-corner {{ color: var(--trig-sub); }}

    /* Combos Structured Grid Panel */
    .combo-panel {{
      display: none;
      margin-top: 14px;
      padding-top: 12px;
      border-top: 1px solid var(--divider);
      grid-template-columns: repeat(auto-fill, minmax(192px, 1fr));
      gap: 8px;
    }}
    .combo-panel.show {{ display: grid; }}
    .combo-pill {{
      appearance: none;
      border: 1px solid var(--line);
      background: var(--surface-raised);
      color: var(--ink-primary);
      border-radius: 8px;
      padding: 4px 10px 4px 4px;
      font-size: 12px;
      cursor: pointer;
      display: flex;
      align-items: center;
      gap: 9px;
      text-align: left;
      touch-action: manipulation;
      transition: border-color 110ms ease, background-color 110ms ease, color 110ms ease;
    }}
    @media (hover: hover) {{
      .combo-pill:hover {{ border-color: var(--ink-primary); }}
    }}
    .combo-pair-badge {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-width: 54px;
      height: 24px;
      padding: 0 6px;
      border-radius: 4px;
      background: var(--surface);
      border: 1px solid var(--line);
      color: var(--ink-primary);
      font-family: {FONT_MONO};
      font-size: 11px;
      font-weight: 700;
      flex: 0 0 auto;
    }}
    .combo-pill-label {{
      font-weight: 500;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      flex: 1 1 auto;
    }}
    .combo-pill-cue {{
      font-family: {FONT_MONO};
      font-size: 10px;
      color: var(--ink-muted);
      flex: 0 0 auto;
    }}
    .combo-pill.active {{
      background: var(--active-fill);
      border-color: var(--active-fill);
      color: var(--active-ink);
    }}
    .combo-pill.active .combo-pair-badge {{
      background: var(--active-ink);
      border-color: var(--active-ink);
      color: var(--active-fill);
    }}
    .combo-pill.active .combo-pill-cue {{ color: var(--active-sub); }}
    .combo-summary-slot {{
      border: 1px dashed var(--slot-bd);
      background: var(--slot-bg);
      color: var(--ink-muted);
      border-radius: 8px;
      min-height: 34px;
      padding: 4px 10px;
      display: flex;
      align-items: center;
      justify-content: center;
      font-family: {FONT_MONO};
      font-size: 10.5px;
      font-weight: 600;
      user-select: none;
    }}

    /* All-Layers Overview Grid (L0 full-width + L1-L8 symmetric 2x4 + Combos full-width) */
    .all-view {{
      display: none;
      flex-direction: column;
      gap: 14px;
    }}
    .all-view.show {{ display: flex; }}
    .all-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 14px;
    }}
    .mini-card.is-hero {{
      grid-column: 1 / -1;
    }}
    .mini-card.is-hero .mini-board {{
      gap: 5px;
      padding: 7px;
      border-radius: 12px;
    }}
    .mini-card.is-hero .mini-key {{
      border-radius: 5px;
      font-size: 12px;
    }}
    .mini-card.is-hero .mini-key .ms {{ font-size: 9.5px; }}
    .mini-card.is-hero .mini-bridge {{ font-size: 15px; }}
    @media (max-width: 860px) {{
      .all-grid {{ grid-template-columns: 1fr; }}
    }}
    .mini-card {{
      border-radius: 14px;
      background: var(--surface-raised);
      border: 1px solid var(--line);
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 8px;
      cursor: pointer;
      transition: border-color 120ms ease;
    }}
    @media (hover: hover) {{
      .mini-card:hover {{ border-color: var(--ink-primary); }}
    }}
    .mini-head {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }}
    .mini-head-left {{
      display: flex;
      align-items: center;
      gap: 7px;
      min-width: 0;
    }}
    .mini-title {{
      font-size: 12.5px;
      font-weight: 700;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }}
    .mini-trig {{
      font-size: 10.5px;
      color: var(--ink-secondary);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }}
    .mini-board {{
      padding: 5px;
      border-radius: 9px;
      background: var(--pcb-bg);
      border: 1px solid var(--pcb-bd);
      display: grid;
      grid-template-columns: repeat(5, minmax(0, 1fr)) minmax(0, 1.5fr) repeat(5, minmax(0, 1fr));
      grid-template-rows: repeat(3, auto);
      gap: 3px;
    }}
    .mini-bridge {{
      grid-column: 6;
      grid-row: 1 / span 2;
      border-radius: 3.5px;
      background: var(--bridge-bg);
      border: 1px solid var(--bridge-bd);
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      font-family: {FONT_MONO};
      font-size: 10px;
      font-weight: 700;
      color: var(--bridge-main);
      line-height: 1.1;
    }}
    .mini-key {{
      width: 100%;
      aspect-ratio: 1 / 1;
      border-radius: 3.5px;
      border: 1px solid var(--key-bd);
      background: var(--key-bg);
      color: var(--key-fg);
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      font-size: 9.5px;
      font-weight: 600;
      line-height: 1.05;
      overflow: hidden;
      padding: 1px;
    }}
    .mini-key.is-center-key {{
      aspect-ratio: 3 / 2;
      height: 100%;
    }}
    .mini-key .ms {{ font-size: 7.5px; color: var(--key-sub); font-weight: 500; }}
    .mini-key.is-none {{
      background: var(--none-bg);
      border-color: var(--none-bd);
      border-style: dashed;
      color: var(--none-dot);
    }}
    .mini-key.is-layer, .mini-key.is-macro {{
      background: var(--key-layer-bg);
      border-color: var(--key-layer-bd);
    }}
    .mini-key.is-center-mo {{
      background: var(--center-mo-bg);
      border-color: var(--center-mo-bd);
      color: var(--center-mo-fg);
    }}
    .mini-key.is-center-mo .ms {{ color: var(--center-mo-sub); }}
    .mini-key.is-tog {{
      background: var(--lock-bg);
      border-color: var(--lock-bd);
      color: var(--lock-ink);
    }}
    .mini-key.is-danger {{
      background: var(--warn-bg);
      border-color: var(--warn-bd);
      color: var(--warn-ink);
    }}
    .mini-key.is-trigger {{
      background: var(--trig-bg);
      border-color: var(--trig-bd);
      border-width: 1.3px;
      border-style: solid;
      color: var(--trig-fg);
    }}
    .mini-key.is-trigger .ms {{ color: var(--trig-sub); }}

    /* Structured CrAnE Bottom Chrome / Inspector Bar */
    .inspector-bar {{
      margin-top: 14px;
      padding: 8px 12px;
      border-radius: 10px;
      background: var(--surface-raised);
      border: 1px solid var(--line);
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 8px 12px;
      font-size: 12px;
    }}
    .inspector-left {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
      min-width: 0;
    }}
    .ins-pos {{
      display: inline-flex;
      align-items: center;
      padding: 2px 7px;
      border-radius: 4px;
      background: var(--surface);
      border: 1px solid var(--line);
      font-family: {FONT_MONO};
      font-size: 11px;
      font-weight: 600;
      color: var(--ink-primary);
      white-space: nowrap;
    }}
    .ins-detail {{
      color: var(--ink-primary);
      font-weight: 500;
    }}
    .ins-code {{
      display: inline-flex;
      align-items: center;
      padding: 2px 7px;
      border-radius: 4px;
      background: var(--canvas);
      border: 1px solid var(--line);
      font-family: {FONT_MONO};
      font-size: 11px;
      color: var(--ink-secondary);
      max-width: 100%;
      overflow-x: auto;
    }}
    .ins-hint {{
      color: var(--ink-secondary);
    }}
    .inspector-right {{
      display: flex;
      align-items: center;
      gap: 8px;
      color: var(--ink-muted);
      font-size: 11px;
      white-space: nowrap;
    }}
    .ins-dot {{ opacity: 0.45; }}

    .portrait-tip {{
      display: none;
      margin-top: 6px;
      font-size: 11.5px;
      color: var(--ink-secondary);
    }}
    .single-stage.hidden {{ display: none; }}

    /* Reduced motion */
    @media (prefers-reduced-motion: reduce) {{
      *, *::before, *::after {{ transition: none !important; }}
    }}

    /* Mobile portrait adaptation */
    @media (max-width: 680px) {{
      .wrap {{
        padding: max(12px, env(safe-area-inset-top)) max(12px, env(safe-area-inset-right)) max(20px, env(safe-area-inset-bottom)) max(12px, env(safe-area-inset-left));
      }}
      header {{ margin-bottom: 10px; gap: 8px; }}
      .brand {{ gap: 7px; }}
      .brand-mark {{ width: 26px; }}
      h1 {{ font-size: 14.5px; }}
      .spec-badge, .subtitle {{ display: none; }}
      .header-actions {{ gap: 4px; }}
      .icon-btn {{ height: 30px; min-width: 30px; padding: 0 6px; }}
      .icon-btn.square {{ width: 30px; }}
      .tabs-shell {{ margin-bottom: 10px; }}
      .tab {{ padding: 6px 9px; }}
      .meta {{ margin-bottom: 8px; }}
      #layer-hint {{ display: none; }}
      .kb-chassis {{ padding: 6px; border-radius: 11px; min-width: 560px; }}
      .kb-grid {{
        grid-template-columns: repeat(5, minmax(0, 1fr)) minmax(0, 1.5fr) repeat(5, minmax(0, 1fr));
        grid-template-rows: repeat(3, auto);
        gap: 4px;
      }}
      .kb-bridge {{ padding: 6px 4px; }}
      .bridge-main {{ font-size: 16px; }}
      .k-top {{ font-size: 12.5px; }}
      .k-top.mono-glyph {{ font-size: 13px; }}
      .k-top.compact {{ font-size: 10.5px; }}
      .k-sub {{ font-size: 10px; }}
      .portrait-tip {{ display: block; }}
      .inspector-right {{ display: none; }}
    }}

    /* Physical mobile landscape adaptation */
    @media (orientation: landscape) and (max-height: 480px) and (max-width: 960px) {{
      .wrap {{
        max-width: none;
        padding: max(8px, env(safe-area-inset-top)) max(14px, env(safe-area-inset-right)) max(10px, env(safe-area-inset-bottom)) max(14px, env(safe-area-inset-left));
      }}
      header {{ margin-bottom: 6px; }}
      h1 {{ font-size: 14px; }}
      .spec-badge, .subtitle {{ display: none; }}
      .icon-btn {{ height: 28px; min-width: 28px; }}
      .icon-btn.square {{ width: 28px; }}
      .tabs-shell {{ margin-bottom: 6px; padding: 3px; }}
      .tab {{ padding: 4px 7px; font-size: 11px; }}
      .meta {{ margin-bottom: 6px; }}
      #layer-hint {{ display: none; }}
      .board-scroll {{ overflow-x: visible; padding: 0; }}
      .kb-chassis {{ padding: 6px; border-radius: 11px; min-width: 0; width: 100%; max-width: 620px; margin: 0 auto; }}
      .kb-grid {{
        grid-template-columns: repeat(5, minmax(0, 1fr)) minmax(0, 1.5fr) repeat(5, minmax(0, 1fr));
        grid-template-rows: repeat(3, auto);
        gap: 4px;
      }}
      .kb-bridge {{ padding: 5px 4px; }}
      .bridge-main {{ font-size: 15px; }}
      .portrait-tip {{ display: none; }}
      .combo-panel {{ margin-top: 8px; padding-top: 8px; gap: 5px; }}
      .inspector-bar {{ margin-top: 8px; padding: 6px 10px; }}
    }}

    /* Manual landscape mode (rotates 90deg automatically on portrait viewports) */
    :root[data-landscape="true"] body {{ overflow: hidden; }}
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
    :root[data-landscape="true"] .wrap {{ max-width: 1020px; padding: 10px 16px 12px; }}
    :root[data-landscape="true"][data-rotate="true"] .wrap {{
      max-width: none;
      padding: max(8px, env(safe-area-inset-right)) max(14px, env(safe-area-inset-bottom)) max(10px, env(safe-area-inset-left)) max(14px, env(safe-area-inset-top));
    }}
    :root[data-landscape="true"] header {{ margin-bottom: 6px; }}
    :root[data-landscape="true"] h1 {{ font-size: 14px; }}
    :root[data-landscape="true"] .spec-badge,
    :root[data-landscape="true"] .subtitle,
    :root[data-landscape="true"] #layer-hint,
    :root[data-landscape="true"] .portrait-tip {{ display: none; }}
    :root[data-landscape="true"] .icon-btn {{ height: 28px; min-width: 28px; }}
    :root[data-landscape="true"] .icon-btn.square {{ width: 28px; }}
    :root[data-landscape="true"] .tabs-shell {{ margin-bottom: 6px; padding: 3px; }}
    :root[data-landscape="true"] .tab {{ padding: 4px 7px; font-size: 11px; }}
    :root[data-landscape="true"] .meta {{ margin-bottom: 6px; }}
    :root[data-landscape="true"] .board-scroll {{ overflow-x: visible; padding: 0; }}
    :root[data-landscape="true"] .kb-chassis {{ padding: 6px; border-radius: 11px; min-width: 0; width: 100%; max-width: 660px; margin: 0 auto; }}
    :root[data-landscape="true"] .kb-grid {{
      grid-template-columns: repeat(5, minmax(0, 1fr)) minmax(0, 1.5fr) repeat(5, minmax(0, 1fr));
      grid-template-rows: repeat(3, auto);
      gap: 4px;
    }}
    :root[data-landscape="true"] .kb-bridge {{ padding: 5px 4px; }}
    :root[data-landscape="true"] .bridge-main {{ font-size: 15px; }}
    :root[data-landscape="true"] .combo-panel {{ margin-top: 8px; padding-top: 8px; gap: 5px; }}
    :root[data-landscape="true"] .inspector-bar {{ margin-top: 8px; padding: 6px 10px; }}
  </style>
</head>
<body>
  <div class="app-shell">
    <div class="wrap">
      <header>
        <div class="brand">
          <div class="brand-mark" aria-hidden="true">
            <svg viewBox="0 0 28 16" width="28" height="16" fill="none">
              <rect x="0.6" y="1.1" width="26.8" height="13.8" rx="3" fill="currentColor" opacity="0.10" stroke="currentColor" stroke-width="1.2"/>
              <rect x="2.6" y="3.0" width="8.4" height="2.4" rx="0.8" fill="currentColor" opacity="0.42"/>
              <rect x="2.6" y="6.8" width="8.4" height="2.4" rx="0.8" fill="currentColor" opacity="0.42"/>
              <rect x="2.6" y="10.6" width="8.4" height="2.4" rx="0.8" fill="currentColor" opacity="0.42"/>
              <rect x="17.0" y="3.0" width="8.4" height="2.4" rx="0.8" fill="currentColor" opacity="0.42"/>
              <rect x="17.0" y="6.8" width="8.4" height="2.4" rx="0.8" fill="currentColor" opacity="0.42"/>
              <rect x="17.0" y="10.6" width="8.4" height="2.4" rx="0.8" fill="currentColor" opacity="0.42"/>
              <rect x="12.1" y="3.0" width="3.8" height="10.0" rx="0.9" fill="currentColor"/>
            </svg>
          </div>
          <div class="title-group">
            <div class="title-row">
              <h1 id="page-title">X.Tips P31n 键位图谱</h1>
              <span class="spec-badge mono">31-KEY · ZMK</span>
            </div>
            <div id="page-subtitle" class="subtitle"></div>
          </div>
        </div>
        <div class="header-actions">
          <button id="lang-toggle" type="button" class="icon-btn mono" aria-label="Switch language" title="中文 / English">EN</button>
          <button id="rotate-toggle" type="button" class="icon-btn square" aria-label="切换横屏模式" aria-pressed="false" title="切换横屏模式"></button>
          <button id="theme-toggle" type="button" class="icon-btn square" aria-label="切换明暗主题" title="切换明暗主题"></button>
          <a id="source-link" class="icon-btn square" href="https://github.com/xhugoliu/p31n/blob/main/boards/shields/p31n/p31n.keymap" target="_blank" rel="noreferrer" aria-label="查看 p31n.keymap 源码" title="查看源码">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <polyline points="16 18 22 12 16 6" />
              <polyline points="8 6 2 12 8 18" />
              <line x1="14" y1="4" x2="10" y2="20" />
            </svg>
          </a>
        </div>
      </header>

      <div class="tabs-shell">
        <div id="tabs" class="tabs" role="tablist"></div>
      </div>

      <div class="meta">
        <div class="meta-main">
          <span id="layer-badge" class="meta-badge"></span>
          <span id="layer-title" class="meta-title"></span>
          <span id="layer-trigger" class="meta-muted"></span>
        </div>
        <div id="layer-hint" class="meta-muted"></div>
      </div>

      <div id="single-stage" class="single-stage">
        <div class="board-scroll">
          <div id="kb-chassis" class="kb-chassis">
            <div id="keyboard" class="kb-grid"></div>
            <svg id="combo-arcs" class="combo-arcs" aria-hidden="true"></svg>
          </div>
        </div>
        <div id="portrait-tip" class="portrait-tip"></div>
        <div id="combo-panel" class="combo-panel"></div>
      </div>

      <div id="all-view" class="all-view"></div>

      <footer class="inspector-bar">
        <div id="inspector" class="inspector-left"></div>
        <div class="inspector-right mono">
          <span id="timing"></span>
          <span class="ins-dot">·</span>
          <span id="shortcut-legend">0–8 / C / A</span>
        </div>
      </footer>
    </div>
  </div>

  <script>
    const DATA = {payload};
    function detectInitialTab() {{
      try {{
        const params = new URLSearchParams(window.location.search);
        const q = (params.get('tab') || '').toUpperCase();
        if (q === 'COMBOS' || q === 'ALL' || DATA.layers.some(l => l.id === q)) return q;
      }} catch (_err) {{}}
      return 'L0';
    }}
    function detectInitialCombo() {{
      try {{
        const params = new URLSearchParams(window.location.search);
        const q = (params.get('combo') || '').trim();
        if (q && DATA.combos.some(c => c.id === q)) return q;
      }} catch (_err) {{}}
      return DATA.combos[0] ? DATA.combos[0].id : '';
    }}

    let activeTab = detectInitialTab();
    let activeComboId = detectInitialCombo();
    let selectedKeyIdx = null;
    let landscapeMode = false;

    const UI = {{
      zh: {{
        docTitle: 'X.Tips P31n 键位图谱',
        h1: 'X.Tips P31n 键位图谱',
        subtitle: '由 boards/shields/p31n/p31n.keymap 自动生成 · 快捷键 0–8 切层 · C 并击 · A 全览',
        langNext: 'EN',
        langAria: 'Switch to English',
        toLight: '切换到浅色纸面',
        toDark: '切换到深色石墨',
        enterLandscape: '切换横屏模式',
        exitLandscape: '退出横屏模式',
        sourceTitle: '查看 p31n.keymap 源码',
        tabCombos: (n) => `并击 ${{n}}`,
        tabAll: '全览',
        combosTitle: (n) => `对称并击（${{n}} 组，仅 L0 生效）`,
        combosTrigger: (ms) => `${{ms}}ms 内同时按下左右对称键触发`,
        combosHint: '悬停或点击按键/标签高亮物理镜像键对',
        allTitle: '全部层与并击总览',
        allTrigger: 'L0–L8 完整键位速查 · 点击任意层卡片进入交互视图',
        allHint: '共 9 层 · 11 组对称并击',
        allCombosHead: '对称并击 · Combos（仅 L0 生效）',
        portraitTip: '左右滑动浏览完整键位，或点右上角横屏图标整屏查看。',
        hold: '按住',
        tap: '单击',
        holdAction: '长按',
        triggerNote: '当前层按住触发键',
        noCombo: '无并击绑定',
        defaultL0Hint: '点击或悬停按键查看 ZMK 绑定；点击底排层键可直接跳转对应层。',
        defaultLayerHint: '反色实心键为当前层按住触发键，中键可锁定/解锁。',
        defaultLayerNoTogHint: '反色实心键为当前层按住触发键；点击或悬停按键查看 ZMK 绑定。',
        defaultAllHint: '点击任意层卡片切换至单层交互视图，按 0–8 / C / A 快速切换。',
        comboSummarySlot: (n, ms) => `${{n}} 组镜像 · ${{ms}}ms`,
        comboBridgeSub: 'SYMMETRIC',
        allJump: '点击进入',
      }},
      en: {{
        docTitle: 'X.Tips P31n Keymap',
        h1: 'X.Tips P31n Keymap',
        subtitle: 'Generated from boards/shields/p31n/p31n.keymap · Keys 0–8 Layers · C Combos · A All',
        langNext: '中',
        langAria: '切换到简体中文',
        toLight: 'Switch to Light Paper',
        toDark: 'Switch to Dark Graphite',
        enterLandscape: 'Enter landscape mode',
        exitLandscape: 'Exit landscape mode',
        sourceTitle: 'View p31n.keymap source',
        tabCombos: (n) => `Combos ${{n}}`,
        tabAll: 'All',
        combosTitle: (n) => `Symmetric Combos (${{n}} pairs, L0 only)`,
        combosTrigger: (ms) => `Press mirror-symmetric keys within ${{ms}}ms`,
        combosHint: 'Hover or click keys / chips to highlight mirror pairs',
        allTitle: 'All Layers & Combos Overview',
        allTrigger: 'L0–L8 complete reference · Click any card to inspect interactively',
        allHint: '9 layers · 11 symmetric combos',
        allCombosHead: 'Symmetric Combos (L0 only)',
        portraitTip: 'Swipe horizontally to pan the board, or tap the landscape icon above.',
        hold: 'HOLD',
        tap: 'Tap',
        holdAction: 'Hold',
        triggerNote: 'Layer hold trigger',
        noCombo: 'No combo assigned',
        defaultL0Hint: 'Hover or click any key to inspect its ZMK binding; click bottom-row layer keys to jump.',
        defaultLayerHint: 'Inverted solid key marks the hold trigger; center key toggles layer lock.',
        defaultLayerNoTogHint: 'Inverted solid key marks the hold trigger; hover or click any key to inspect.',
        defaultAllHint: 'Click any layer card to focus, or use 0–8 / C / A shortcuts.',
        comboSummarySlot: (n, ms) => `${{n}} PAIRS · ${{ms}}ms`,
        comboBridgeSub: 'SYMMETRIC',
        allJump: 'Open',
      }}
    }};

    function detectInitialLang() {{
      try {{
        const params = new URLSearchParams(window.location.search);
        const q = (params.get('lang') || '').toLowerCase();
        if (q === 'en' || q === 'zh') return q;
        const saved = localStorage.getItem('p31n-lang');
        if (saved === 'en' || saved === 'zh') return saved;
      }} catch (_err) {{}}
      return /^zh/i.test(navigator.language || 'zh') ? 'zh' : 'en';
    }}

    let lang = detectInitialLang();

    const ICONS = {{
      sun: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>',
      moon: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.5 14.5A8.5 8.5 0 1 1 9.5 3.5a7 7 0 0 0 11 11z"/></svg>',
      landscape: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="2.5" y="6.5" width="19" height="11" rx="2.2"/><line x1="18.5" y1="10.5" x2="18.5" y2="13.5"/></svg>',
      portrait: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="6.5" y="2.5" width="11" height="19" rx="2.2"/><line x1="10.5" y1="18.5" x2="13.5" y2="18.5"/></svg>'
    }};

    const tabsEl = document.getElementById('tabs');
    const singleStageEl = document.getElementById('single-stage');
    const allViewEl = document.getElementById('all-view');
    const chassisEl = document.getElementById('kb-chassis');
    const kbEl = document.getElementById('keyboard');
    const arcsEl = document.getElementById('combo-arcs');
    const badgeEl = document.getElementById('layer-badge');
    const titleEl = document.getElementById('layer-title');
    const triggerEl = document.getElementById('layer-trigger');
    const hintEl = document.getElementById('layer-hint');
    const comboPanelEl = document.getElementById('combo-panel');
    const inspectorEl = document.getElementById('inspector');
    const timingEl = document.getElementById('timing');
    const pageTitleEl = document.getElementById('page-title');
    const pageSubtitleEl = document.getElementById('page-subtitle');
    const portraitTipEl = document.getElementById('portrait-tip');
    const sourceLinkEl = document.getElementById('source-link');
    const langToggle = document.getElementById('lang-toggle');
    const themeToggle = document.getElementById('theme-toggle');
    const rotateToggle = document.getElementById('rotate-toggle');
    const darkMq = window.matchMedia('(prefers-color-scheme: dark)');

    timingEl.textContent = `MT/LT ${{DATA.tappingTermMs}}ms · Combo ${{DATA.comboTimeoutMs}}ms`;

    function t(key) {{ return UI[lang][key]; }}
    function isAscii(s) {{ return /^[\\x00-\\x7F]*$/.test(s || ''); }}

    function isDarkTheme() {{
      const cur = document.documentElement.getAttribute('data-theme');
      return cur ? cur === 'dark' : darkMq.matches;
    }}

    function syncThemeIcon() {{
      const dark = isDarkTheme();
      themeToggle.innerHTML = dark ? ICONS.sun : ICONS.moon;
      const label = dark ? t('toLight') : t('toDark');
      themeToggle.setAttribute('aria-label', label);
      themeToggle.setAttribute('title', label);
    }}

    try {{
      const params = new URLSearchParams(window.location.search);
      const qTheme = (params.get('theme') || '').toLowerCase();
      if (qTheme === 'light' || qTheme === 'dark') {{
        document.documentElement.setAttribute('data-theme', qTheme);
      }} else {{
        const saved = localStorage.getItem('p31n-theme');
        if (saved === 'light' || saved === 'dark') {{
          document.documentElement.setAttribute('data-theme', saved);
        }}
      }}
    }} catch (_err) {{}}

    themeToggle.addEventListener('click', () => {{
      const next = isDarkTheme() ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', next);
      try {{ localStorage.setItem('p31n-theme', next); }} catch (_err) {{}}
      syncThemeIcon();
    }});
    darkMq.addEventListener('change', syncThemeIcon);

    langToggle.addEventListener('click', () => {{
      lang = lang === 'zh' ? 'en' : 'zh';
      try {{ localStorage.setItem('p31n-lang', lang); }} catch (_err) {{}}
      render();
    }});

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
      const label = landscapeMode ? t('exitLandscape') : t('enterLandscape');
      rotateToggle.setAttribute('aria-label', label);
      rotateToggle.setAttribute('title', label);
      if (activeTab === 'COMBOS') requestAnimationFrame(drawComboArcs);
    }}

    rotateToggle.addEventListener('click', () => {{
      landscapeMode = !landscapeMode;
      syncViewportAndRotate();
    }});
    window.addEventListener('resize', syncViewportAndRotate);
    if (window.visualViewport) {{
      window.visualViewport.addEventListener('resize', syncViewportAndRotate);
    }}
    if (typeof ResizeObserver !== 'undefined') {{
      new ResizeObserver(() => {{
        if (activeTab === 'COMBOS') drawComboArcs();
      }}).observe(chassisEl);
    }}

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
          selectedKeyIdx = null;
          render();
        }}
      }} else if (e.key === 'c' || e.key === 'C') {{
        activeTab = 'COMBOS';
        selectedKeyIdx = null;
        render();
      }} else if (e.key === 'a' || e.key === 'A') {{
        activeTab = 'ALL';
        selectedKeyIdx = null;
        render();
      }}
    }});

    function setInspectorHint(text) {{
      inspectorEl.innerHTML = '';
      const span = document.createElement('span');
      span.className = 'ins-hint';
      span.textContent = text;
      inspectorEl.appendChild(span);
    }}

    function setInspectorStructured(posText, detailText, codeText) {{
      inspectorEl.innerHTML = '';
      if (posText) {{
        const pos = document.createElement('span');
        pos.className = 'ins-pos';
        pos.textContent = posText;
        inspectorEl.appendChild(pos);
      }}
      if (detailText) {{
        const det = document.createElement('span');
        det.className = 'ins-detail';
        det.textContent = detailText;
        inspectorEl.appendChild(det);
      }}
      if (codeText) {{
        const code = document.createElement('span');
        code.className = 'ins-code';
        code.textContent = codeText;
        inspectorEl.appendChild(code);
      }}
    }}

    function syncStaticChrome() {{
      document.documentElement.lang = lang === 'zh' ? 'zh-CN' : 'en';
      document.title = t('docTitle');
      pageTitleEl.textContent = t('h1');
      pageSubtitleEl.textContent = t('subtitle');
      portraitTipEl.textContent = t('portraitTip');
      langToggle.textContent = t('langNext');
      langToggle.setAttribute('aria-label', t('langAria'));
      langToggle.setAttribute('title', t('langAria'));
      sourceLinkEl.setAttribute('aria-label', t('sourceTitle'));
      sourceLinkEl.setAttribute('title', t('sourceTitle'));
      syncThemeIcon();
      syncViewportAndRotate();
    }}

    function renderTabs() {{
      tabsEl.innerHTML = '';
      let activeBtn = null;

      function addTab(id, code, label) {{
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.role = 'tab';
        const isActive = id === activeTab;
        btn.setAttribute('aria-selected', isActive ? 'true' : 'false');
        btn.className = 'tab' + (isActive ? ' active' : '');
        if (code) {{
          const cSpan = document.createElement('span');
          cSpan.className = 'tab-code';
          cSpan.textContent = code;
          btn.appendChild(cSpan);
        }}
        const lSpan = document.createElement('span');
        lSpan.textContent = label;
        btn.appendChild(lSpan);
        btn.addEventListener('click', () => {{
          activeTab = id;
          selectedKeyIdx = null;
          render();
        }});
        if (isActive) activeBtn = btn;
        tabsEl.appendChild(btn);
      }}

      DATA.layers.forEach(l => addTab(l.id, l.id, l.shortRole[lang]));
      const spacer = document.createElement('div');
      spacer.className = 'tab-spacer';
      tabsEl.appendChild(spacer);
      const sep = document.createElement('div');
      sep.className = 'tab-sep';
      tabsEl.appendChild(sep);
      addTab('COMBOS', '', t('tabCombos')(DATA.combos.length));
      addTab('ALL', '', t('tabAll'));

      if (activeBtn && typeof activeBtn.scrollIntoView === 'function') {{
        activeBtn.scrollIntoView({{ inline: 'nearest', block: 'nearest' }});
      }}
    }}

    function keyClasses(key, idx, isBase, isTrigger, isComboHit, isCombos, hasCombo, isSelected) {{
      const cls = ['keycap'];
      if (idx === 25) cls.push('is-center-key');
      if (isCombos) {{
        if (isComboHit) cls.push('is-combo-hit');
        else if (hasCombo) cls.push('is-combo-peer');
        else cls.push('is-none');
        return cls.join(' ');
      }}
      if (isTrigger) {{
        cls.push('is-trigger');
      }} else if (isBase && idx === 25) {{
        cls.push('is-center-mo');
      }} else if (key.kind === 'none') {{
        cls.push('is-none');
      }} else if (key.danger) {{
        cls.push('is-danger');
      }} else if (key.kind === 'tog') {{
        cls.push('is-tog');
      }} else if (key.kind === 'layer') {{
        cls.push('is-layer');
      }} else if (key.kind === 'macro') {{
        cls.push('is-macro');
      }}
      if (isSelected) cls.push('is-selected');
      return cls.join(' ');
    }}

    function inspectKey(idx, layer, isTrigger) {{
      const key = layer.keys[idx];
      const base = DATA.baseLabels[lang][idx];
      const posStr = `#${{String(idx).padStart(2, '0')}} · ${{base}}`;
      const tapTxt = key.tap[lang];
      const subTxt = key.sub[lang];
      let detail = '';
      if (isTrigger && key.kind === 'none') {{
        detail = t('triggerNote');
      }} else if (key.kind === 'none') {{
        detail = '—';
      }} else if (subTxt) {{
        detail = `${{t('tap')}} ${{tapTxt}} · ${{t('holdAction')}} ${{subTxt}}`;
      }} else {{
        detail = tapTxt;
      }}
      if (isTrigger && key.kind !== 'none') {{
        detail += ` · ${{t('triggerNote')}}`;
      }}
      setInspectorStructured(posStr, detail, key.code[lang]);
    }}

    function inspectCombo(c) {{
      const cue = c.pairMacro ? ' ↔' : '';
      setInspectorStructured(c.pair, `${{c.label[lang]}}${{cue}}`, c.code[lang]);
    }}

    function updateBridge(layer, isCombos, selectedCombo) {{
      const bridge = kbEl.querySelector('.kb-bridge');
      if (!bridge) return;
      const mainEl = bridge.querySelector('.bridge-main');
      const subEl = bridge.querySelector('.bridge-sub');
      if (isCombos && selectedCombo) {{
        const lbl = selectedCombo.short[lang];
        mainEl.textContent = lbl;
        mainEl.className = 'bridge-main' + (lbl.length > 4 || !isAscii(lbl) ? ' compact' : '');
        subEl.textContent = selectedCombo.pair;
      }} else {{
        mainEl.textContent = layer.id;
        mainEl.className = 'bridge-main';
        subEl.textContent = layer.index === 0 ? layer.tag : layer.holdBadge[lang];
      }}
    }}

    function drawComboArcs() {{
      arcsEl.innerHTML = '';
      if (activeTab !== 'COMBOS') return;
      const selectedCombo = DATA.combos.find(c => c.id === activeComboId);
      if (!selectedCombo) return;

      const [k1, k2] = selectedCombo.keys;
      const b1 = kbEl.querySelector(`button[data-idx="${{k1}}"]`);
      const b2 = kbEl.querySelector(`button[data-idx="${{k2}}"]`);
      if (!b1 || !b2) return;

      const cr = chassisEl.getBoundingClientRect();
      if (cr.width <= 0 || cr.height <= 0) return;

      // Account for potential 90deg CSS rotation in manual landscape mode
      const isRotated = document.documentElement.getAttribute('data-rotate') === 'true';
      const r1 = b1.getBoundingClientRect();
      const r2 = b2.getBoundingClientRect();

      let x1, y1, x2, y2, w, h;
      if (isRotated) {{
        w = cr.height;
        h = cr.width;
        x1 = (r1.top + r1.height / 2) - cr.top;
        y1 = cr.right - (r1.left + r1.width / 2);
        x2 = (r2.top + r2.height / 2) - cr.top;
        y2 = cr.right - (r2.left + r2.width / 2);
      }} else {{
        w = cr.width;
        h = cr.height;
        x1 = (r1.left + r1.width / 2) - cr.left;
        y1 = (r1.top + r1.height / 2) - cr.top;
        x2 = (r2.left + r2.width / 2) - cr.left;
        y2 = (r2.top + r2.height / 2) - cr.top;
      }}

      arcsEl.setAttribute('viewBox', `0 0 ${{w.toFixed(1)}} ${{h.toFixed(1)}}`);

      // Route crisp Keymote-style Bézier connector cleanly inside the dark PCB bezel / inter-row channels
      const row = selectedCombo.row;
      const edgeOffset = isRotated ? (r1.width / 2) : (r1.height / 2);
      const dist = Math.abs(x2 - x1);
      let py, cy;
      if (row === 0) {{
        py = y1 - edgeOffset + 0.5;
        const arch = Math.min(8.5, Math.max(5.5, dist * 0.018));
        cy = py - arch;
      }} else if (row === 1) {{
        py = y1 + edgeOffset - 0.5;
        const arch = Math.min(5.5, Math.max(3.5, dist * 0.011));
        cy = py + arch;
      }} else {{
        py = y1 + edgeOffset - 0.5;
        const arch = Math.min(8.5, Math.max(5.5, dist * 0.018));
        cy = py + arch;
      }}
      const c1x = x1 + (x2 - x1) * 0.25;
      const c2x = x1 + (x2 - x1) * 0.75;
      const d = `M ${{x1.toFixed(1)}} ${{py.toFixed(1)}} C ${{c1x.toFixed(1)}} ${{cy.toFixed(1)}}, ${{c2x.toFixed(1)}} ${{cy.toFixed(1)}}, ${{x2.toFixed(1)}} ${{py.toFixed(1)}}`;

      const ns = 'http://www.w3.org/2000/svg';
      const mk = (tag, attrs) => {{
        const el = document.createElementNS(ns, tag);
        Object.entries(attrs).forEach(([k, v]) => el.setAttribute(k, String(v)));
        return el;
      }};

      // Subtle dark halo + crisp light stroke + technical pin dots over dark PCB
      arcsEl.appendChild(mk('path', {{
        d, fill: 'none', stroke: 'var(--arc-halo)', 'stroke-width': 4.2, 'stroke-linecap': 'round'
      }}));
      arcsEl.appendChild(mk('path', {{
        d, fill: 'none', stroke: 'var(--arc-stroke)', 'stroke-width': 1.6, 'stroke-linecap': 'round'
      }}));
      [x1, x2].forEach(px => {{
        arcsEl.appendChild(mk('circle', {{ cx: px.toFixed(1), cy: py.toFixed(1), r: 4.2, fill: 'var(--arc-halo)' }}));
        arcsEl.appendChild(mk('circle', {{ cx: px.toFixed(1), cy: py.toFixed(1), r: 2.6, fill: 'var(--arc-stroke)' }}));
      }});
    }}

    function renderKeyboard() {{
      kbEl.innerHTML = '';
      arcsEl.innerHTML = '';
      const isCombos = activeTab === 'COMBOS';
      const layer = isCombos ? DATA.layers[0] : DATA.layers.find(l => l.id === activeTab);
      const selectedCombo = DATA.combos.find(c => c.id === activeComboId);
      const hitSet = new Set(isCombos && selectedCombo ? selectedCombo.keys : []);

      // Matte-black 1.5u x 2u X.Tips controller cover plate with 4 precision corner screws
      const bridge = document.createElement('div');
      bridge.className = 'kb-bridge';
      bridge.innerHTML = '<span class="kb-screw tl"></span><span class="kb-screw tr"></span><span class="kb-screw bl"></span><span class="kb-screw br"></span><span class="bridge-top">X.Tips</span><span class="bridge-main"></span><span class="bridge-sub"></span>';
      kbEl.appendChild(bridge);
      updateBridge(layer, isCombos, selectedCombo);

      const slots = [
        [1, 1, 0], [1, 2, 1], [1, 3, 2], [1, 4, 3], [1, 5, 4], [1, 7, 5], [1, 8, 6], [1, 9, 7], [1, 10, 8], [1, 11, 9],
        [2, 1, 10], [2, 2, 11], [2, 3, 12], [2, 4, 13], [2, 5, 14], [2, 7, 15], [2, 8, 16], [2, 9, 17], [2, 10, 18], [2, 11, 19],
        [3, 1, 20], [3, 2, 21], [3, 3, 22], [3, 4, 23], [3, 5, 24], [3, 6, 25], [3, 7, 26], [3, 8, 27], [3, 9, 28], [3, 10, 29], [3, 11, 30]
      ];

      slots.forEach(([row, col, idx]) => {{
        const key = layer.keys[idx];
        const base = DATA.baseLabels[lang][idx];
        const isTrigger = !isCombos && layer.triggers.includes(idx);
        const isHit = hitSet.has(idx);
        const comboOfKey = isCombos ? DATA.combos.find(c => c.keys.includes(idx)) : null;

        const btn = document.createElement('button');
        btn.type = 'button';
        btn.dataset.idx = String(idx);
        btn.style.gridRow = String(row);
        btn.style.gridColumn = String(col);
        btn.className = keyClasses(key, idx, !isCombos && layer.index === 0, isTrigger, isHit, isCombos, Boolean(comboOfKey), selectedKeyIdx === idx);

        if (!isCombos && key.kind === 'none' && !isTrigger) {{
          const dot = document.createElement('span');
          dot.className = 'k-top mono-glyph';
          dot.textContent = '·';
          btn.appendChild(dot);
        }} else {{
          const tapText = isCombos
            ? base
            : (isTrigger && key.kind === 'none' ? t('hold') : key.tap[lang]);

          if (tapText) {{
            const top = document.createElement('span');
            const asciiShort = isAscii(tapText) && tapText.length <= 4;
            top.className = 'k-top' + (asciiShort ? ' mono-glyph' : '') + (tapText.length > 4 ? ' compact' : '');
            top.textContent = tapText;
            btn.appendChild(top);
          }}

          const subText = isCombos
            ? (isHit ? selectedCombo.short[lang] : (comboOfKey ? comboOfKey.pair.replace(/\\s+/g, '') : ''))
            : (activeTab === 'L0'
                ? (key.sub[lang] || '')
                : (isTrigger && key.kind !== 'none' ? t('hold') : (key.sub[lang] || '')));

          if (subText) {{
            const sub = document.createElement('span');
            const accent = (!isCombos && activeTab === 'L0' && key.kind === 'layer');
            sub.className = 'k-sub' + (isAscii(subText) ? ' mono-sub' : '') + (accent ? ' accent' : '');
            sub.textContent = subText;
            btn.appendChild(sub);
          }}

          if (isCombos && isHit && selectedCombo && selectedCombo.pairMacro) {{
            const corner = document.createElement('span');
            corner.className = 'k-corner';
            corner.textContent = '↔';
            btn.appendChild(corner);
          }}
        }}

        btn.addEventListener('mouseenter', () => {{
          if (isCombos) {{
            if (comboOfKey) {{
              activeComboId = comboOfKey.id;
              renderCombos();
              highlightCombos();
              inspectCombo(comboOfKey);
            }} else {{
              setInspectorStructured(`#${{String(idx).padStart(2, '0')}} · ${{base}}`, t('noCombo'), '');
            }}
          }} else {{
            inspectKey(idx, layer, isTrigger);
          }}
        }});

        btn.addEventListener('click', () => {{
          if (isCombos) {{
            if (comboOfKey) {{
              activeComboId = comboOfKey.id;
              renderCombos();
              highlightCombos();
              inspectCombo(comboOfKey);
            }}
            return;
          }}
          if (activeTab === 'L0' && key.jump) {{
            activeTab = key.jump;
            selectedKeyIdx = null;
            render();
          }} else {{
            selectedKeyIdx = idx;
            kbEl.querySelectorAll('button[data-idx]').forEach(el => {{
              el.classList.toggle('is-selected', Number(el.dataset.idx) === idx);
            }});
            inspectKey(idx, layer, isTrigger);
          }}
        }});

        kbEl.appendChild(btn);
      }});

      if (isCombos) requestAnimationFrame(drawComboArcs);
    }}

    function highlightCombos() {{
      const selectedCombo = DATA.combos.find(c => c.id === activeComboId);
      const hitSet = new Set(selectedCombo ? selectedCombo.keys : []);
      updateBridge(DATA.layers[0], true, selectedCombo);

      kbEl.querySelectorAll('button[data-idx]').forEach(btn => {{
        const idx = Number(btn.dataset.idx);
        const hit = hitSet.has(idx);
        const key = DATA.layers[0].keys[idx];
        const comboOfKey = DATA.combos.find(c => c.keys.includes(idx));
        btn.className = keyClasses(key, idx, false, false, hit, true, Boolean(comboOfKey), false);
        const sub = btn.querySelector('.k-sub');
        if (sub) {{
          const txt = hit ? selectedCombo.short[lang] : (comboOfKey ? comboOfKey.pair.replace(/\\s+/g, '') : '');
          sub.textContent = txt;
          sub.className = 'k-sub' + (isAscii(txt) ? ' mono-sub' : '');
        }}
        const oldCorner = btn.querySelector('.k-corner');
        if (oldCorner) oldCorner.remove();
        if (hit && selectedCombo && selectedCombo.pairMacro) {{
          const corner = document.createElement('span');
          corner.className = 'k-corner';
          corner.textContent = '↔';
          btn.appendChild(corner);
        }}
      }});
      drawComboArcs();
    }}

    function renderCombos() {{
      comboPanelEl.innerHTML = '';
      DATA.combos.forEach(c => {{
        const pill = document.createElement('button');
        pill.type = 'button';
        pill.className = 'combo-pill' + (c.id === activeComboId ? ' active' : '');

        const pairEl = document.createElement('span');
        pairEl.className = 'combo-pair-badge';
        pairEl.textContent = c.pair;
        pill.appendChild(pairEl);

        const lblEl = document.createElement('span');
        lblEl.className = 'combo-pill-label';
        lblEl.textContent = c.label[lang];
        pill.appendChild(lblEl);

        if (c.pairMacro) {{
          const cue = document.createElement('span');
          cue.className = 'combo-pill-cue';
          cue.textContent = '↔';
          pill.appendChild(cue);
        }}

        const activate = () => {{
          activeComboId = c.id;
          renderCombos();
          highlightCombos();
          inspectCombo(c);
        }};
        pill.addEventListener('mouseenter', activate);
        pill.addEventListener('click', activate);
        comboPanelEl.appendChild(pill);
      }});
      const slot = document.createElement('div');
      slot.className = 'combo-summary-slot';
      slot.textContent = t('comboSummarySlot')(DATA.combos.length, DATA.comboTimeoutMs);
      comboPanelEl.appendChild(slot);
    }}

    function renderAllView() {{
      allViewEl.innerHTML = '';
      const grid = document.createElement('div');
      grid.className = 'all-grid';

      const slots = [
        [1, 1, 0], [1, 2, 1], [1, 3, 2], [1, 4, 3], [1, 5, 4], [1, 7, 5], [1, 8, 6], [1, 9, 7], [1, 10, 8], [1, 11, 9],
        [2, 1, 10], [2, 2, 11], [2, 3, 12], [2, 4, 13], [2, 5, 14], [2, 7, 15], [2, 8, 16], [2, 9, 17], [2, 10, 18], [2, 11, 19],
        [3, 1, 20], [3, 2, 21], [3, 3, 22], [3, 4, 23], [3, 5, 24], [3, 6, 25], [3, 7, 26], [3, 8, 27], [3, 9, 28], [3, 10, 29], [3, 11, 30]
      ];

      DATA.layers.forEach(layer => {{
        const card = document.createElement('div');
        card.className = 'mini-card' + (layer.index === 0 ? ' is-hero' : '');
        card.role = 'button';
        card.tabIndex = 0;

        const openLayer = () => {{
          activeTab = layer.id;
          selectedKeyIdx = null;
          render();
        }};
        card.addEventListener('click', openLayer);
        card.addEventListener('keydown', (e) => {{
          if (e.key === 'Enter' || e.key === ' ') {{ e.preventDefault(); openLayer(); }}
        }});

        const head = document.createElement('div');
        head.className = 'mini-head';
        const left = document.createElement('div');
        left.className = 'mini-head-left';
        const badge = document.createElement('span');
        badge.className = 'meta-badge';
        badge.textContent = layer.id;
        const ttl = document.createElement('span');
        ttl.className = 'mini-title';
        ttl.textContent = layer.title[lang].split('·').slice(1).join('·').trim() || layer.title[lang];
        left.appendChild(badge);
        left.appendChild(ttl);

        const trig = document.createElement('span');
        trig.className = 'mini-trig mono';
        trig.textContent = layer.index === 0 ? layer.tag : layer.holdBadge[lang];
        head.appendChild(left);
        head.appendChild(trig);
        card.appendChild(head);

        const board = document.createElement('div');
        board.className = 'mini-board';
        const bridge = document.createElement('div');
        bridge.className = 'mini-bridge';
        bridge.textContent = layer.id;
        board.appendChild(bridge);

        slots.forEach(([row, col, idx]) => {{
          const key = layer.keys[idx];
          const isTrigger = layer.index !== 0 && layer.triggers.includes(idx);
          const cell = document.createElement('div');
          cell.style.gridRow = String(row);
          cell.style.gridColumn = String(col);
          const cls = ['mini-key'];
          if (idx === 25) cls.push('is-center-key');
          if (isTrigger) cls.push('is-trigger');
          else if (layer.index === 0 && idx === 25) cls.push('is-center-mo');
          else if (key.kind === 'none') cls.push('is-none');
          else if (key.danger) cls.push('is-danger');
          else if (key.kind === 'tog') cls.push('is-tog');
          else if (key.kind === 'layer') cls.push('is-layer');
          else if (key.kind === 'macro') cls.push('is-macro');
          cell.className = cls.join(' ');

          if (key.kind === 'none' && !isTrigger) {{
            cell.textContent = '·';
          }} else {{
            const tapTxt = isTrigger && key.kind === 'none' ? t('hold') : key.tap[lang];
            const subTxt = layer.index === 0 ? key.sub[lang] : '';
            const mainSpan = document.createElement('span');
            mainSpan.textContent = tapTxt;
            cell.appendChild(mainSpan);
            if (subTxt) {{
              const subSpan = document.createElement('span');
              subSpan.className = 'ms';
              subSpan.textContent = subTxt;
              cell.appendChild(subSpan);
            }}
          }}
          board.appendChild(cell);
        }});

        card.appendChild(board);
        grid.appendChild(card);
      }});

      allViewEl.appendChild(grid);

      // Bottom full-width Combos summary card inside All view
      const cCard = document.createElement('div');
      cCard.className = 'mini-card';
      cCard.addEventListener('click', () => {{
        activeTab = 'COMBOS';
        render();
      }});
      const cHead = document.createElement('div');
      cHead.className = 'mini-head';
      cHead.innerHTML = `<div class="mini-head-left"><span class="meta-badge">CMB</span><span class="mini-title">${{t('allCombosHead')}}</span></div><span class="mini-trig mono">${{DATA.combos.length}} · ${{DATA.comboTimeoutMs}}ms</span>`;
      cCard.appendChild(cHead);

      const cGrid = document.createElement('div');
      cGrid.className = 'combo-panel show';
      cGrid.style.marginTop = '2px';
      cGrid.style.paddingTop = '0';
      cGrid.style.borderTop = 'none';
      DATA.combos.forEach(c => {{
        const pill = document.createElement('div');
        pill.className = 'combo-pill';
        pill.innerHTML = `<span class="combo-pair-badge">${{c.pair}}</span><span class="combo-pill-label">${{c.label[lang]}}</span>${{c.pairMacro ? '<span class="combo-pill-cue">↔</span>' : ''}}`;
        pill.addEventListener('click', (e) => {{
          e.stopPropagation();
          activeComboId = c.id;
          activeTab = 'COMBOS';
          render();
        }});
        cGrid.appendChild(pill);
      }});
      const cSlot = document.createElement('div');
      cSlot.className = 'combo-summary-slot';
      cSlot.textContent = t('comboSummarySlot')(DATA.combos.length, DATA.comboTimeoutMs);
      cGrid.appendChild(cSlot);
      cCard.appendChild(cGrid);
      allViewEl.appendChild(cCard);
    }}

    function render() {{
      syncStaticChrome();
      renderTabs();

      if (activeTab === 'ALL') {{
        badgeEl.textContent = 'ALL';
        titleEl.textContent = t('allTitle');
        triggerEl.textContent = t('allTrigger');
        hintEl.textContent = t('allHint');
        singleStageEl.classList.add('hidden');
        allViewEl.classList.add('show');
        renderAllView();
        setInspectorHint(t('defaultAllHint'));
        return;
      }}

      singleStageEl.classList.remove('hidden');
      allViewEl.classList.remove('show');

      if (activeTab === 'COMBOS') {{
        badgeEl.textContent = 'CMB';
        titleEl.textContent = t('combosTitle')(DATA.combos.length);
        triggerEl.textContent = t('combosTrigger')(DATA.comboTimeoutMs);
        hintEl.textContent = t('combosHint');
        comboPanelEl.classList.add('show');
        renderKeyboard();
        renderCombos();
        const c = DATA.combos.find(x => x.id === activeComboId);
        if (c) inspectCombo(c);
      }} else {{
        const layer = DATA.layers.find(l => l.id === activeTab);
        badgeEl.textContent = layer.id;
        titleEl.textContent = layer.title[lang].split('·').slice(1).join('·').trim() || layer.title[lang];
        triggerEl.textContent = layer.trigger[lang];
        hintEl.textContent = layer.hint[lang];
        comboPanelEl.classList.remove('show');
        renderKeyboard();
        const hasTog = layer.keys[25] && layer.keys[25].rawCode.startsWith('&tog ');
        setInspectorHint(activeTab === 'L0' ? t('defaultL0Hint') : (hasTog ? t('defaultLayerHint') : t('defaultLayerNoTogHint')));
      }}
    }}

    render();
  </script>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Render P31n CrAnE-style keymap SVGs, icon, and bilingual HTML.")
    parser.add_argument("--check", action="store_true", help="Exit non-zero if generated files differ.")
    args = parser.parse_args()

    data = parse_keymap()
    outputs = {
        DOCS_DIR / ".nojekyll": "",
        DOCS_DIR / "p31n-icon.svg": render_brand_icon_svg(),
        DOCS_DIR / "keymap-overview-light.svg": render_overview_svg(data, "light", "zh"),
        DOCS_DIR / "keymap-overview-dark.svg": render_overview_svg(data, "dark", "zh"),
        DOCS_DIR / "keymap-overview-en-light.svg": render_overview_svg(data, "light", "en"),
        DOCS_DIR / "keymap-overview-en-dark.svg": render_overview_svg(data, "dark", "en"),
        DOCS_DIR / "keymap-layers-light.svg": render_layers_svg(data, "light", "zh"),
        DOCS_DIR / "keymap-layers-dark.svg": render_layers_svg(data, "dark", "zh"),
        DOCS_DIR / "keymap-layers-en-light.svg": render_layers_svg(data, "light", "en"),
        DOCS_DIR / "keymap-layers-en-dark.svg": render_layers_svg(data, "dark", "en"),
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
