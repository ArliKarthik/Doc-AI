from app.processing.cleaner import clean


def test_clean_text():
    text = (
        "ＡＩ   Document\n\n\n"
        "Intelli-\ngence\x00  Assistant"
    )

    cleaned_text = clean(text)

    assert "AI Document" in cleaned_text
    assert "Intelligence" in cleaned_text
    assert "\x00" not in cleaned_text
    assert "\n\n\n" not in cleaned_text
    assert "  " not in cleaned_text