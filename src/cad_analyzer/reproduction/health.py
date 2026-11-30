"""Classify known native warnings without treating them as successful geometry."""
import re


def warning_kind(detail):
    warning=detail.get("warning")
    if not warning:
        return None
    d=detail["definition"]
    if d.get("operation")=="join" and re.fullmatch(
            r"the joined piece doesn't touch .+, so .+ is now in \d+ separate pieces \(New Body makes it a body of its own\)",warning):
        return "disconnected_join"
    if d.get("operation")=="cut" and warning=="the cut removes no material; check where its profile lies, the direction and the distance":
        return "empty_cut"
    return "unknown:"+warning


def warning_inventory(snapshot):
    return [{"step":index,"type":entry["detail"]["type_name"],"warning":warning_kind(entry["detail"])}
            for index,entry in enumerate(snapshot["features"],1)
            if warning_kind(entry["detail"])]
