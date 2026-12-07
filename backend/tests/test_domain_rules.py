from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src" / "main.py"


def test_business_rule_messages_are_in_portuguese():
    source = SRC.read_text(encoding="utf-8")
    for text in ("O veículo não está disponível", "modal do veículo", "não pode entrar em manutenção", "não está em andamento"):
        assert text in source
