"""Read and validate the project-owned native runtime selection."""
from pathlib import Path
import re
import yaml


def load_runtime(project: Path) -> dict:
    path = project / "runtime.yml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or set(data) != {"solidcraft"}:
        raise ValueError(f"Expected solidcraft settings: {path}")
    config = data["solidcraft"]
    if not isinstance(config, dict) or set(config) != {"image", "version"}:
        raise ValueError(f"Expected solidcraft image and version: {path}")
    image, version = config["image"], config["version"]
    if not isinstance(image, str) or not re.fullmatch(
        r"ghcr\.io/brainboxemb/cad-solidcraft:(?:v\d+\.\d+\.\d+)", image
    ):
        raise ValueError("Select an exact released cad-solidcraft image tag")
    if not isinstance(version, str) or not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError("Expected exact SolidCraft version (quoted string)")
    return config


def verify_engine(config, supported_version, check_version):
    """Refuse a mismatched analyzer before inspecting any model."""
    if config["version"] != supported_version:
        raise ValueError(
            f"runtime.yml expects SolidCraft {config['version']}; "
            f"installed analyzer supports {supported_version}"
        )
    return check_version("solidcraft-cli")
