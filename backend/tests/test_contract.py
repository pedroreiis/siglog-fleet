from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[2]


def test_openapi_contains_frontend_list_endpoints():
    spec = yaml.safe_load((ROOT / "openapi.yaml").read_text(encoding="utf-8"))
    assert "/routes" in spec["paths"] and "get" in spec["paths"]["/routes"]
    assert "/maintenance" in spec["paths"] and "get" in spec["paths"]["/maintenance"]
