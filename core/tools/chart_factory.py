import json
import re
from html import escape
from pathlib import Path

from core.tools.file_factory import _FONTS, _out

COLORS = ["#19e3c2", "#ff9a3c", "#b06bff", "#38bdf8", "#ff4fd8", "#3fb950"]


def extract_blocks(text: str) -> list[tuple[str, dict]]:
    out = []
    for kind in ("chart", "table", "drawing"):
        for m in re.finditer(r"```" + kind + r"\s*(\{.*?\})\s*```", text, re.S):
            try:
                out.append((kind, json.loads(m.group(1))))
            except Exception:
                pass
    return out


def render_chart_svg(spec: dict, w: int = 640, h: int = 360) -> str:
    t = spec.get("type", "bar")
    labels = spec.get("labels", [])
    series = spec.get("series", [{"name": "", "values": []}])
    vals = [
        v for s in series for v in s.get("values", []) if isinstance(v, (int, float))
    ]
    vmax, vmin = max(vals or [1], 1), min(min(vals or [0]), 0)
    p, iw, ih = 46, w - 62, h - 80
    x = lambda i: p + iw * (i / (len(labels) - 1) if len(labels) > 1 else 0.5)
    y = lambda v: 34 + ih * (1 - (v - vmin) / ((vmax - vmin) or 1))
    s = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        f'<rect width="{w}" height="{h}" fill="#07141c"/>',
        f'<text x="{p}" y="22" fill="#e8f6f2" font-family="Arial" font-size="15">{escape(str(spec.get("title", "")))}</text>',
    ]
    if t == "pie":
        tot = sum(vals) or 1
        a0, cx, cy, R = -1.5708, w / 2, h / 2 + 8, min(iw, ih) / 2
        for i, v in enumerate(series[0].get("values", [])):
            a1 = a0 + 2 * 3.1416 * v / tot
            large = 1 if (a1 - a0) > 3.1416 else 0
            s.append(
                f'<path d="M{cx} {cy} L{cx + R * __import__("math").cos(a0)} {cy + R * __import__("math").sin(a0)} '
                f'A{R} {R} 0 {large} 1 {cx + R * __import__("math").cos(a1)} {cy + R * __import__("math").sin(a1)} Z" '
                f'fill="{COLORS[i % 6]}" opacity=".9"/>'
            )
            a0 = a1
        for i, l in enumerate(labels):
            s.append(
                f'<text x="{p + i * 90}" y="{h - 8}" fill="{COLORS[i % 6]}" font-size="11">{escape(str(l))}</text>'
            )
    else:
        s.append(
            f'<line x1="{p}" y1="{y(0)}" x2="{w - 16}" y2="{y(0)}" stroke="#19e3c2" opacity=".4"/>'
        )
        for si, se in enumerate(series):
            v = se.get("values", [])
            c = COLORS[si % 6]
            if t == "bar":
                bw = iw / max(len(labels), 1) / len(series) * 0.8
                for i, val in enumerate(v):
                    bx = (
                        p
                        + iw * (i + 0.5) / len(labels)
                        - bw * len(series) / 2
                        + si * bw
                    )
                    s.append(
                        f'<rect x="{bx}" y="{y(max(val, 0))}" width="{bw}" height="{abs(y(val) - y(0))}" fill="{c}" rx="3"/>'
                    )
            elif t == "scatter":
                for i, val in enumerate(v):
                    s.append(f'<circle cx="{x(i)}" cy="{y(val)}" r="4" fill="{c}"/>')
            else:
                d = " ".join(
                    ("M" if i == 0 else "L") + f"{x(i)} {y(val)}"
                    for i, val in enumerate(v)
                )
                s.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="2.5"/>')
                s += [
                    f'<circle cx="{x(i)}" cy="{y(val)}" r="3" fill="{c}"/>'
                    for i, val in enumerate(v)
                ]
        for i, l in enumerate(labels):
            s.append(
                f'<text x="{x(i)}" y="{h - 10}" fill="#9fb8c4" font-size="10" text-anchor="middle">{escape(str(l))}</text>'
            )
    s.append("</svg>")
    return "\n".join(s)


def save_chart_svg(spec: dict, title: str) -> Path:
    p = _out(title, "svg")
    p.write_text(render_chart_svg(spec), encoding="utf-8")
    return p


def save_chart_png(spec: dict, title: str) -> Path:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager

    font = next((f for f in _FONTS if f.exists()), None)
    if font:
        font_manager.fontManager.addfont(str(font))
        plt.rcParams["font.family"] = font_manager.FontProperties(
            fname=str(font)
        ).get_name()
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    fig.patch.set_facecolor("#07141c")
    ax.set_facecolor("#07141c")
    ax.tick_params(colors="#9fb8c4")
    ax.title.set_color("#e8f6f2")
    for sp in ax.spines.values():
        sp.set_color("#19e3c2")
    labels, series, t = (
        spec.get("labels", []),
        spec.get("series", []),
        spec.get("type", "bar"),
    )
    if t == "pie" and series:
        ax.pie(
            series[0].get("values", []),
            labels=labels,
            colors=COLORS,
            autopct="%1.0f%%",
            textprops={"color": "#e8f6f2"},
        )
    else:
        xs = range(len(labels))
        for i, se in enumerate(series):
            v = se.get("values", [])
            c = COLORS[i % 6]
            if t == "bar":
                ax.bar(
                    [xx + i * 0.8 / max(len(series), 1) for xx in xs],
                    v,
                    width=0.8 / max(len(series), 1),
                    color=c,
                    label=se.get("name"),
                )
            elif t == "scatter":
                ax.scatter(xs, v, color=c, label=se.get("name"))
            else:
                ax.plot(xs, v, color=c, marker="o", label=se.get("name"))
        ax.set_xticks(list(xs))
        ax.set_xticklabels(labels, color="#9fb8c4")
        ax.legend(facecolor="#07141c", labelcolor="#e8f6f2")
    ax.set_title(spec.get("title", ""))
    fig.tight_layout()
    path = _out(title, "png")
    fig.savefig(path, facecolor=fig.get_facecolor())
    plt.close(fig)
    return path


def table_to_md(spec: dict) -> str:
    h = [str(c) for c in spec.get("header", [])]
    lines = ["| " + " | ".join(h) + " |", "|" + "|".join("---" for _ in h) + "|"]
    lines += ["| " + " | ".join(str(c) for c in r) + " |" for r in spec.get("rows", [])]
    return "\n".join(lines)


def save_table_xlsx(spec: dict, title: str) -> Path:
    from core.tools.file_factory import save_xlsx

    return save_xlsx(title, table_to_md(spec))
