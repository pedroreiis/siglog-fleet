def test_business_rule_messages_are_in_portuguese():
    source = open("src/main.py", encoding="utf-8").read()
    for text in ("O veículo não está disponível", "modal do veículo", "não pode entrar em manutenção", "não está em andamento"):
        assert text in source

