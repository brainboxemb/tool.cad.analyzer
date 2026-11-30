"""Recover measured closed line/arc regions, with area validation.

SolidCraft inspection reports circular arcs in native CCW endpoint order.
Check that interpretation against the independently measured region area.
Reject unsupported/ambiguous connectivity rather than repairing shapes.
"""
from math import atan2, dist, isclose, isfinite, pi, sin


class ProfileError(ValueError):
    pass


def emit(sketch, variable, plane):
    lines=[]
    for start,segments in regions(sketch):
        if all(s[0]=="line" for s in segments):
            vertices=[start]+[s[1] for s in segments[:-1]]
            if len(vertices)<3:
                raise ProfileError("Degenerate polygon")
            lines.append(f"{variable}.add(Polygon2D({vertices!r}, plane={plane!r}))")
        else:
            lines.append(f"profile = {variable}.profile(start={start!r})")
            for segment in segments:
                if segment[0]=="line":
                    lines.append(f"profile.line_to({segment[1]!r})")
                elif segment[0]=="through":
                    lines.append(f"profile.arc_through_to({segment[1]!r}, through={segment[2]!r})")
                else:
                    _,end,center,clockwise=segment
                    lines.append(f"profile.arc_center_to({end!r}, center={center!r}, clockwise={clockwise!r})")
            lines.append("profile.close()")
    return lines


def point(row):
    if len(row) != 2 or not all(type(x) in (float,int) and isfinite(x) for x in row):
        raise ProfileError("Invalid measured point")
    return tuple(row)


def regions(sketch):
    profiles = sketch["profiles"]
    curves = {c["id"]:c for c in sketch["curves"]}
    if not profiles or len(curves) != len(sketch["curves"]):
        raise ProfileError("Missing or duplicate profile geometry")
    used = set()
    through_points = {}
    for constraint in sketch.get('constraints', []):
        if constraint.get('type') != 'point_on_curve':
            continue
        ci, point_index = constraint.get('c'), constraint.get('p')
        points = sketch.get('points', [])
        if type(ci) is not int or type(point_index) is not int or not 0 <= ci < len(sketch['curves']) or not 0 <= point_index < len(points):
            raise ProfileError('Invalid native point-on-curve references')
        curve = sketch['curves'][ci]
        if curve['type'] == 'arc' and points[point_index].get('fixed'):
            through_points.setdefault(curve['id'], []).append(point(points[point_index]['at']))
    result = []
    for p in profiles:
        ids = p["curves"]
        if p.get("holes") or not ids or len(ids) != len(set(ids)) or used.intersection(ids):
            raise ProfileError("Nested or shared region boundaries unsupported")
        used.update(ids)
        remaining = [curves[i] for i in ids]
        if any(c.get("construction") or c["type"] not in ("line","arc") for c in remaining):
            raise ProfileError("Only measured line/arc boundaries supported")
        first = remaining.pop(0)
        start = point(first["start_at"])
        end = point(first["end_at"])
        sequence = [(first, False)]
        while remaining:
            options = [(c,rev) for c in remaining for rev in (False,True)
                       if dist(end,point(c["end_at" if rev else "start_at"])) <= 1e-8]
            if len(options) != 1:
                raise ProfileError("Ambiguous or disconnected boundary")
            c,rev = options[0]
            remaining.remove(c)
            sequence.append((c,rev))
            end = point(c["start_at" if rev else "end_at"])
        if dist(start,end) > 1e-8:
            raise ProfileError("Open boundary")
        area = 0.0
        segments = []
        current = start
        for i,(c,rev) in enumerate(sequence):
            a,b = point(c["start_at"]),point(c["end_at"])
            contribution = (a[0]*b[1]-a[1]*b[0])/2
            target = start if i==len(sequence)-1 else (a if rev else b)
            if c["type"] == "line":
                segments.append(("line",target))
            else:
                center = point(c["center_at"])
                r = c["radius"]
                if r <= 0 or not all(isclose(dist(q,center),r,abs_tol=1e-8,rel_tol=1e-9) for q in (a,b,current,target)):
                    raise ProfileError("Inconsistent measured arc radius")
                angle = (atan2(b[1]-center[1],b[0]-center[0])-atan2(a[1]-center[1],a[0]-center[0]))%(2*pi)
                if angle < 1e-9 or 2*pi-angle < 1e-9:
                    raise ProfileError("Degenerate arc")
                contribution += r*r*(angle-sin(angle))/2
                candidates = [q for q in through_points.get(c["id"],[])
                              if dist(q,a)>1e-8 and dist(q,b)>1e-8]
                if len(candidates)>1:
                    raise ProfileError("Multiple native arc through points")
                if candidates:
                    q=candidates[0]
                    partial=(atan2(q[1]-center[1],q[0]-center[0])-atan2(a[1]-center[1],a[0]-center[0]))%(2*pi)
                    if not isclose(dist(q,center),r,abs_tol=1e-8,rel_tol=1e-9) or not 0<partial<angle:
                        raise ProfileError("Native through point contradicts measured arc")
                    segments.append(("through",target,q))
                else:
                    segments.append(("arc",target,center,rev))
            current = target
            area += -contribution if rev else contribution
        if not isclose(abs(area),p["area_mm2"],abs_tol=1e-5,rel_tol=1e-9):
            raise ProfileError(f"Native arc/loop area mismatch: {area} versus {p['area_mm2']}")
        result.append((start,segments))
    if used != set(curves):
        raise ProfileError("Unconsumed sketch curves")
    return result
