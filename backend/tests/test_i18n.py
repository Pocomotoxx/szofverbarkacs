import pytest

from app.core.i18n import DEFAULT_LANGUAGE, MESSAGES, negotiate_language, translate


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        (None, "en"),
        ("", "en"),
        ("hu", "hu"),
        ("hu-HU,hu;q=0.9,en;q=0.8", "hu"),
        ("en-US,en;q=0.9,hu;q=0.8", "en"),
        ("de,hu;q=0.5", "hu"),
        ("de,fr", "en"),
        ("hu;q=0, en", "en"),
        ("hu;q=abc", "en"),
    ],
)
def test_negotiate_language(header: str | None, expected: str) -> None:
    assert negotiate_language(header) == expected


def test_hungarian_catalogue_covers_every_english_code() -> None:
    assert set(MESSAGES["hu"]) == set(MESSAGES[DEFAULT_LANGUAGE])


def test_translate_formats_params_and_falls_back_to_english() -> None:
    assert translate("invalid_transition", "hu", {"from_state": "draft", "to_state": "closed"}) == (
        "Érvénytelen állapotváltás: draft -> closed"
    )
    assert translate("token_expired", "de") == "Token expired"
