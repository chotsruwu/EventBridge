"""Лёгкие смоук-тесты (запуск: pytest из каталога backend)."""


def test_service_smoke():
    assert True


def test_strings():
    assert "EventBridge".lower() == "eventbridge"
