import pytest

from twenty import rules


def test_line_must_be_2_to_200_characters():
    assert rules.clean_line("  Is   it\talive? ") == "Is it alive?"
    assert rules.clean_line("ab") == "ab"
    assert len(rules.clean_line("x" * 200)) == 200
    for bad in ("", "a", " a ", "x" * 201):
        with pytest.raises(rules.BadMove):
            rules.clean_line(bad)


def test_guess_matches_name_and_aliases_ignoring_case_and_articles():
    assert rules.is_correct("aeroplane", "An Airplane!")
    assert rules.is_correct("cat", "the KITTEN")
    assert not rules.is_correct("cat", "dog")


def test_mentions_secret_uses_whole_words():
    assert rules.mentions_secret("cat", "It is a cat.")
    assert not rules.mentions_secret("cat", "It can catch mice.")


def test_every_secret_has_a_category_and_enough_facts():
    assert len(rules.SECRETS) == len(rules.BY_ID)
    for secret in rules.SECRETS:
        assert secret["category"]
        assert len(secret["facts"]) >= 4          # the fallback hint uses facts[3]
        assert rules.fallback_hint(secret["id"]).endswith(".")
