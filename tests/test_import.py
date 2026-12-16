"""Smoke test: ověří, že jde balíček aplikace importovat."""


def test_balicek_jde_importovat() -> None:
    import budget_app

    assert budget_app is not None