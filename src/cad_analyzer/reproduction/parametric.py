"""Conservative, review-only parameter sharing for generated Forge source."""

from collections import defaultdict
import math
import re

from ..model import feature_component


def propose_sharing(snapshot: dict, recognition: dict, mapping: dict) -> list:
    """Identify cylinder-cut diameter families with explicit expression evidence.

    Matching native expressions support review, not proof of recovered intent.
    The original independent fields and placements remain the baseline.
    """
    if recognition.get("source_sha256") != snapshot["source"]["sha256"]:
        raise ValueError("Recognition belongs to another native source")
    details = {entry["detail"]["id"]: entry["detail"]
               for entry in snapshot["features"]}
    fields = defaultdict(list)
    for field in mapping["scalar_fields"]:
        fields[field["feature_id"]].append(field)
    known = {item["name"] for item in snapshot["parameters"]}
    proposals = []
    for group in recognition["groups"]:
        if group["kind"] != "CylinderFeature":
            continue
        members = group["members"]
        ids = sorted(member["feature_id"] for member in members)
        if len(ids) < 2 or len(ids) != len(set(ids)):
            continue
        if any(member["warning"] or member["operation"] != "cut"
               for member in members):
            continue
        if any(details[i].get("type_name") != "CylinderFeature"
               or any(details[i].get(key) for key in ("warning", "error", "suppressed", "rolled_back"))
               for i in ids):
            continue
        definitions = [details[i]["definition"] for i in ids]
        first = definitions[0]
        try:
            owners = {feature_component(details[i], snapshot.get("components", [])) for i in ids}
        except ValueError:
            continue
        if len(owners) != 1:
            continue
        if any(d["operation"] != "cut" or d["axis"] != first["axis"]
               or d.get("participants") != first.get("participants")
               for d in definitions):
            continue
        if not isinstance(first.get("participants"), list) or len(first["participants"]) != 1:
            continue
        rows = []
        heights = []
        for feature in ids:
            diameters = [f for f in fields[feature] if f["quantity"] == "diameter"]
            lengths = [f for f in fields[feature] if f["quantity"] == "height"]
            if len(diameters) != 1 or len(lengths) != 1:
                break
            rows.append(diameters[0])
            heights.append(lengths[0])
        if len(rows) != len(ids):
            continue
        expression = rows[0]["native_expression"]
        if not isinstance(expression, str) or not (
            set(re.findall(r"\b[A-Za-z_][A-Za-z_0-9]*\b", expression)) & known
        ):
            continue
        if any(row["native_expression"] != expression
               or row["native_unit"] != "mm" or row["factor"] != 2
               or row["feature_type"] != "CylinderFeature"
               or row["emitted_value"] != rows[0]["emitted_value"]
               or row["native_value"] != rows[0]["native_value"]
               for row in rows):
            continue
        if any(row["native_unit"] != "mm" or row["factor"] != 1
               or row["emitted_value"] != heights[0]["emitted_value"]
               for row in heights):
            continue
        value = rows[0]["emitted_value"]
        if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
            continue
        proposals.append({
            "parameter": "cut_" + "_".join(str(i) for i in ids) + "_diameter",
            "feature_ids": ids,
            "fields": [row["field"] for row in rows],
            "native_parameter_ids": [row["parameter_id"] for row in rows],
            "native_expression": expression,
            "default_mm": value,
            "confidence": "review_candidate",
            "reason": "Matching native diameter expressions and repeated cylinder cut semantics",
        })
    return proposals


def generate_candidate(source: str, proposal: dict, *, diameter_mm=None) -> str:
    """Share one explicitly selected family; preserve all other source lines."""
    value = proposal["default_mm"] if diameter_mm is None else diameter_mm
    if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
        raise ValueError("Expected a finite positive diameter")
    parameter = proposal["parameter"]
    fields = proposal["fields"]
    if (not re.fullmatch(r"cut_[0-9_]+_diameter", parameter)
            or len(fields) < 2 or len(fields) != len(set(fields))
            or any(not re.fullmatch(r"f[0-9]+_radius", field) for field in fields)):
        raise ValueError("Invalid generated-field proposal")
    if re.search(r"\b" + parameter + r"\b", source):
        raise ValueError("Shared name already exists")
    lines = source.splitlines(keepends=True)
    declarations = {f: f"    {f} = {proposal['default_mm']!r}\n" for f in fields}
    for declaration in declarations.values():
        if lines.count(declaration) != 1:
            raise ValueError("Unexpected baseline field declaration")
    # Replace only the generator's diameter keyword, never arbitrary substrings.
    for field in fields:
        if len(re.findall(r"\bself\." + field + r"\b", source)) != 1:
            raise ValueError("Unexpected generated field use count")
        if source.count("d=self." + field + ",") != 1:
            raise ValueError("Expected a single cylinder diameter use")
    emitted = False
    output = []
    for line in lines:
        if line in declarations.values():
            if not emitted:
                output.append(f"    {parameter} = {value!r}\n")
                emitted = True
            continue
        for field in fields:
            line = line.replace("d=self." + field + ",", "d=self." + parameter + ",")
        output.append(line)
    return "".join(output).replace(
        "Generated from native evidence; independent editable feature values, not recovered design intent.",
        "Review candidate: shared cylinder diameters; original design intent is not recovered.",
        1,
    )


def generate_combined_candidate(source: str, proposals, *, edits=None) -> str:
    """Combine independent families; each edit is keyed by a shared parameter."""
    edits = dict(edits or {})
    names, fields, features = set(), set(), set()
    for proposal in proposals:
        name = proposal["parameter"]
        members = set(proposal["fields"])
        ids = set(proposal["feature_ids"])
        if name in names or fields & members or features & ids:
            raise ValueError("Overlapping sharing families")
        names.add(name)
        fields.update(members)
        features.update(ids)
    if not edits.keys() <= names:
        raise ValueError("Edit must name a selected shared parameter")
    for proposal in proposals:
        source = generate_candidate(source, proposal,
                                    diameter_mm=edits.get(proposal["parameter"]))
    return source
