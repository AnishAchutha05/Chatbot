from scripts.seed_exam_faqs import validate_record


def test_validate_record_accepts_valid():
    rec = {"id":"faq-1","question":"Q?","answer":"A","category":"Results","keywords":["r"]}
    assert validate_record(rec) == []


def test_validate_record_rejects_missing_fields():
    rec = {"id":"faq-1","question":"","answer":"A","category":"Results","keywords":[]}
    errs = validate_record(rec)
    assert any("missing question" in e for e in errs)
