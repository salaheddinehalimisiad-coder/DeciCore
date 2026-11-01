import pytest

from mcda_core.formatting import fr_number, parse_number


@pytest.mark.parametrize(
    ("value", "digits", "expected"),
    [
        (10, 0, "10"),  # bug de la revue : 10 s'affichait « 1 »
        (20.0, 0, "20"),
        (100.0, 2, "100"),
        (4200.0, 4, "4 200"),
        (8.5, 4, "8,5"),
        (0.25, 2, "0,25"),
        (1 / 3, 4, "0,3333"),
        (-0.00001, 2, "0"),  # jamais « -0 »
        (-3.2, 2, "-3,2"),
        (1234.5, 1, "1\u202f234,5"),  # milliers séparés aussi pour les décimaux
        (-1500, 0, "-1\u202f500"),
    ],
)
def test_fr_number(value, digits, expected):
    assert fr_number(value, digits) == expected


def test_missing_values_and_minus():
    assert fr_number(None) == ""
    assert fr_number(float("nan"), empty="—") == "—"
    assert fr_number(-30, typographic_minus=True) == "−30"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("4200", 4200.0),
        ("4 200", 4200.0),
        ("4\u00a0200", 4200.0),  # espace insécable (copier-coller depuis Excel)
        ("4\u202f200", 4200.0),  # espace fine, celle qu'écrit fr_number
        ("8,5", 8.5),
        ("8.5", 8.5),
        ("\u22123", -3.0),
        ("  ", None),
    ],
)
def test_parse_number(text, expected):
    assert parse_number(text) == expected


@pytest.mark.parametrize("value", [0.25, 1234.5, -1500.0, 4200.0, 1 / 3])
def test_parse_reads_what_fr_number_writes(value):
    assert parse_number(fr_number(value, typographic_minus=True)) == pytest.approx(value, abs=1e-4)


def test_parse_number_rejects_text():
    with pytest.raises(ValueError, match="n'est pas un nombre"):
        parse_number("douze")
