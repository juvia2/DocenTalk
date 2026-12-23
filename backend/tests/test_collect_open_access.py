from scripts.collect_open_access import QUALIFIER, RIJKS_ROLE, norm


def mine(statement: str, name: str) -> bool:
    """rijks_works 가 작가 본인 작품으로 받아들이는지 (같은 판정식)."""
    m = RIJKS_ROLE.match(statement)
    return bool(m) and norm(m.group(2)) == norm(name) and not QUALIFIER.search(m.group(2))


def test_rijks_accepts_the_artist_and_a_signature():
    assert mine("painter: Frans Hals", "Frans Hals")
    assert mine("painter: Frans Hals (signed by artist)", "Frans Hals")
    assert mine("draftsman (artist): Pieter Bruegel (I)", "Pieter Bruegel (I)")


def test_rijks_rejects_uncertain_or_inscribed_attributions():
    assert not mine("draftsman (artist): Frans Hals (possibly)", "Frans Hals")
    assert not mine("printmaker: Pieter Bruegel (I) (mentioned on object)", "Pieter Bruegel (I)")
    assert not mine("photographer: Atelier Frans Hals, The Hague", "Frans Hals")
    assert not mine("publisher: Hieronymus Cock (mentioned on object)", "Hieronymus Cock")


def test_aic_first_line_must_be_the_artist():
    from scripts.collect_open_access import aic_attribution_ok

    mich = {norm("Michelangelo Buonarroti"), norm("Michelangelo")}
    assert not aic_attribution_ok("Henri Regnault (French, 1843-1871)", mich)  # 'after Michelangelo' 는 둘째 줄
    assert not aic_attribution_ok("Annibale Carracci, after", {norm("Annibale Carracci")})
    assert not aic_attribution_ok("Unknown artist (German, 16th century)", {norm("Albrecht Dürer")})
    assert aic_attribution_ok("Giovanni Francesco Barbieri, called Guercino", {norm("Guercino")})
    assert aic_attribution_ok("Katsushika Hokusai 葛飾 北斎 (Japanese, 1760-1849)", {norm("Katsushika Hokusai")})
