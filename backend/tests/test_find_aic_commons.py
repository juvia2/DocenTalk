from scripts.find_aic_commons import rejected, whole_files


def test_rejected_keeps_public_domain_and_drops_photographer_licenses():
    pd = {"file": "Monet - Bordighera.jpg", "via": "wikidata P4610", "license": "Public domain"}
    assert rejected(pd, "Oil on canvas") is None
    photo = {"file": "Bust of Paris (Chicago, Art Inst) 01.jpg", "via": "commons source link", "license": "CC BY 4.0"}
    assert rejected(photo, "Marble")
    assert rejected({**pd, "license": None}, "Oil on canvas")


def test_rejected_drops_wikidata_print_images_not_from_aic():
    loc = {"file": "Hokusai - The Great Wave LCCN2008660568.jpg", "via": "wikidata P4610", "license": "Public domain"}
    assert rejected(loc, "Color woodblock print; oban")
    aic = {**loc, "file": "Hokusai - Great Wave - 1925.3245 - Art Institute of Chicago.jpg"}
    assert rejected(aic, "Color woodblock print; oban") is None
    linked = {**loc, "via": "commons source link"}  # 파일 설명이 AIC 작품 페이지를 출처로 단 경우
    assert rejected(linked, "Color woodblock print; oban") is None


def test_whole_files_skips_details():
    assert whole_files(["File:B detail.jpg", "File:A.jpg", "File:A.jpg", "File:C.jpg"]) == ["A.jpg", "C.jpg"]
    assert whole_files(["File:Painting (detail).jpg"]) == []


def test_rejected_drops_book_page_scans():
    scan = {"file": "A descriptive and illustrated catalogue of 150 paintings (1911) (14577674747).jpg",
            "via": "commons source link", "license": "No restrictions"}
    assert rejected(scan, "Oil on canvas") == "책 쪽 스캔"
