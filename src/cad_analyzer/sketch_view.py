"""Deterministic SVG drawing of captured sketch lines/circles, never a guessed shape."""
from html import escape
from math import isfinite
from pathlib import Path


def pair(value):
    return isinstance(value, list) and len(value) == 2 and all(
        type(x) in (int, float) and isfinite(x) for x in value)


def point_labels(detail):
    """Stable short labels in native point order; keep the original ID in the table."""
    return {p["id"]: f"P{i}" for i, p in enumerate(
        (p for p in detail.get("points", []) if p.get("id") != "origin"), 1)}


def frame(detail):
    """Use positive world axes for axis-aligned planes, otherwise native u/v."""
    plane = detail.get("world_plane", {})
    directions = [plane.get("x_dir"), plane.get("y_dir")]
    origin = plane.get("origin")
    axes = []
    for d in directions:
        if not isinstance(d, list) or len(d) != 3:
            break
        indices = [i for i, v in enumerate(d) if abs(abs(v)-1) < 1e-9]
        if len(indices) != 1 or any(abs(v) > 1e-9 for i, v in enumerate(d) if i != indices[0]):
            break
        axes.append((indices[0], d[indices[0]]))
    if len(axes) == 2 and axes[0][0] != axes[1][0] and isinstance(origin, list) and len(origin) == 3:
        def transform(p):
            return tuple(origin[i] + sign*p[j] for j, (i, sign) in enumerate(axes))
        return transform, tuple("XYZ"[i] for i, _ in axes)
    return lambda p: tuple(p), ("u", "v")


def sketch_svg(detail):
    """Return SVG and a coverage note; unsupported types are explicitly omitted."""
    transform, axes = frame(detail)
    shapes, bounds, skipped = [], [], []
    for c in detail.get("curves", []):
        kind = c.get("type")
        if kind == "line" and pair(c.get("start_at")) and pair(c.get("end_at")):
            a, b = transform(c["start_at"]), transform(c["end_at"])
            shapes.append((c, "line", a, b))
            bounds.extend([a, b])
        elif kind == "circle" and pair(c.get("center_at")) and type(c.get("radius")) in (int,float) and isfinite(c["radius"]) and c["radius"] > 0:
            a, r = transform(c["center_at"]), c["radius"]
            shapes.append((c, "circle", a, r))
            bounds.extend([(a[0]-r,a[1]-r),(a[0]+r,a[1]+r)])
        else:
            skipped.append(str(c.get("id", "?")) + ":" + str(kind))
    if not shapes:
        return None, "No supported captured line/circle geometry to draw."
    labels = point_labels(detail)
    points = [(p, transform(p["at"])) for p in detail.get("points", [])
              if p.get("id") in labels and pair(p.get("at"))]
    bounds.extend(x for _, x in points)
    x0, x1 = min(x for x,y in bounds), max(x for x,y in bounds)
    y0, y1 = min(y for x,y in bounds), max(y for x,y in bounds)
    scale = min(570/max(x1-x0,1e-9), 410/max(y1-y0,1e-9), 1e6)
    def xy(p):
        return 355+(p[0]-(x0+x1)/2)*scale, 265-(p[1]-(y0+y1)/2)*scale
    def fmt(x):
        return f"{x:.3f}"
    note = f"Displayed in {'world' if axes != ('u','v') else 'sketch-local'} {axes[0]}/{axes[1]} axes. Equal scale; dashed lines are construction geometry."
    if skipped:
        note += " Not drawn: " + ", ".join(skipped) + ". See captured geometry."
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="710" height="550" viewBox="0 0 710 550" role="img">',
             f'<title>Sketch {escape(str(detail["id"]))}</title><desc>{escape(note)}</desc>',
             '<rect width="710" height="550" fill="#ffffff"/>',
             '<g font-family="sans-serif" font-size="15" fill="#25364a">',
             f'<text x="24" y="27">Sketch {escape(str(detail["id"]))} — {escape("/".join(axes))} plane view</text>',
             '<g fill="none" stroke="#154568" stroke-width="2.4" stroke-linejoin="round">']
    for c, kind, a, b in shapes:
        x,y = xy(a)
        dash = ' stroke-dasharray="6 4" stroke="#8595a5"' if c.get("construction") else ''
        title = f'<title>{escape(str(c.get("id", "")))}</title>'
        if kind == "line":
            ex,ey = xy(b)
            parts.append(f'<line x1="{fmt(x)}" y1="{fmt(y)}" x2="{fmt(ex)}" y2="{fmt(ey)}"{dash}>{title}</line>')
        else:
            parts.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="{fmt(b*scale)}"{dash}>{title}</circle>')
    parts.append('</g>')
    for p, at in points:
        x,y = xy(at)
        parts.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="3" fill="#007c83"/>')
        # Put the label next to the exact captured point; native names remain in the table.
        parts.append(f'<text x="{fmt(x+7)}" y="{fmt(y-7)}" font-size="13" paint-order="stroke" stroke="white" stroke-width="3">{escape(labels[p["id"]])}</text>')
    parts.extend(['<path d="M28 513 h35 M28 513 v-35" stroke="#25364a" fill="none" stroke-width="1.5"/>',
                  f'<text x="68" y="518">+{axes[0]}</text><text x="18" y="473">+{axes[1]}</text>',
                  f'<text x="150" y="522" font-size="13">Visible extent: {x1-x0:.6g} × {y1-y0:.6g} mm (captured geometry)</text>',
                  '</g></svg>'])
    return "\n".join(parts)+"\n", note


def write_sketches(snapshot, out: Path):
    result = {}
    for item in snapshot["sketches"]:
        detail = item["detail"]
        if detail is None:
            continue
        svg, note = sketch_svg(detail)
        name = f"sketch-{int(item['summary']['id'])}.svg"
        if svg is not None:
            (out / "sketches").mkdir(exist_ok=True)
            (out / "sketches" / name).write_text(svg, encoding="utf-8")
        result[item["summary"]["id"]] = (f"sketches/{name}" if svg else None, note)
    return result
