from pathlib import Path
import yaml


def test_openapi_contains_frontend_list_endpoints():
    spec = yaml.safe_load(Path("openapi.yaml").read_text())
    assert "/routes" in spec["paths"] and "get" in spec["paths"]["/routes"]
    assert "/maintenance" in spec["paths"] and "get" in spec["paths"]["/maintenance"]

