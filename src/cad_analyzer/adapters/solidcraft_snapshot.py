"""Normalize the observed SolidCraft 0.50.0 capture format."""
from pathlib import Path

from ..model import indexed, read_json


def load_snapshot(folder: Path) -> dict:
    manifest = read_json(folder / "capture.json")
    if manifest.get("schema") not in ("capture/1", "capture/2") or manifest.get("engine") != "solidcraft" or manifest.get("source_unchanged") is not True:
        raise ValueError("Not a successful SolidCraft capture")
    batches = manifest.get("batches") if manifest["schema"] == "capture/2" else [
        {"requests": "requests.json", "responses": "responses.json", "request_count": manifest["request_count"]}]
    requests, responses, evidence_files = [], [], []
    for batch in batches:
        # Capture paths are local names, never arbitrary external paths.
        for key in ("requests", "responses"):
            name = batch[key]
            if Path(name).name != name or name in (".", ".."):
                raise ValueError("Invalid capture evidence path")
        batch_requests = read_json(folder / batch["requests"])["commands"]
        batch_responses = read_json(folder / batch["responses"])
        if not isinstance(batch_responses, list) or len(batch_requests) != len(batch_responses) or len(batch_requests) != batch["request_count"]:
            raise ValueError("Capture batch request/response count mismatch")
        evidence_files.extend({"file": batch["responses"], "index": i} for i in range(len(batch_responses)))
        requests.extend(batch_requests)
        responses.extend(batch_responses)
    if len(requests) != manifest["request_count"]:
        raise ValueError("Capture request/response count mismatch")
    groups = {}
    for index, (request, response) in enumerate(zip(requests, responses)):
        if not isinstance(response, dict):
            raise ValueError(f"Invalid response at index {index}")
        groups.setdefault(request["command"], []).append((index, response))

    def one(name):
        entries = groups.get(name, [])
        if len(entries) != 1:
            raise ValueError(f"Expected exactly one {name} response")
        return entries[0]

    ri, revision = one("document.revision")
    di, doc = one("document.inspect")
    pi, params = one("parameters.list")
    ci, components = one("component.list")

    def details(command):
        rows = groups.get(command, [])
        indexed([row for _, row in rows], "id")
        return {row["id"]: (i, row) for i, row in rows}

    feature_details = details("timeline.inspect")
    sketch_details = details("sketch.inspect")
    timeline = indexed(doc["timeline"], "id")
    sketches = indexed(doc["sketches"], "id")
    if not feature_details.keys() <= timeline.keys() or not sketch_details.keys() <= sketches.keys():
        raise ValueError("Detail response does not belong to captured document")

    if manifest.get("scope") == "automatic" and (feature_details.keys() != timeline.keys() or sketch_details.keys() != sketches.keys()):
        raise ValueError("Incomplete automatic detail capture")

    def with_details(row, detail, source):
        data = {"summary": row, "evidence": [source]}
        if detail is not None:
            i, value = detail
            if value.get("name") != row.get("name"):
                raise ValueError("Detail name mismatch")
            data.update(detail=value, evidence=[source, i])
        else:
            data["detail"] = None
        return data

    return {
        "schema": "snapshot/0.1",
        "source": {"engine": manifest["engine"], "version": manifest["version"],
                   "sha256": manifest["source_sha256"], "name": manifest["source_name"]},
        "document": {"identity": revision["document_id"], "session_revision": revision["revision"],
                     "units": doc["units"], "marker": doc["marker"], "evidence": [ri, di]},
        "features": [with_details(row, feature_details.get(key), di) for key, row in timeline.items()],
        "sketches": [with_details(row, sketch_details.get(key), di) for key, row in sketches.items()],
        "parameters": params["parameters"],
        "parameter_cycles": params["cycles"],
        "bodies": doc["bodies"],
        "components": components["components"],
        "coverage": {"feature_details": list(feature_details), "sketch_details": list(sketch_details),
                     "scope": manifest.get("scope", "selected"), "evidence_files": evidence_files,
                     "parameters_evidence": pi, "bodies_evidence": di, "components_evidence": ci},
    }
