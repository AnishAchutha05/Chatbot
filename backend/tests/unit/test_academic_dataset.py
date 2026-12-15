import json
from collections import Counter
from pathlib import Path

from scripts.seed_academic_faqs import validate_dataset, validate_record, EXPECTED_SUBJECTS


def test_academic_dataset_has_100_records_and_10_per_subject():
    path = Path(__file__).resolve().parents[2] / "data" / "academic_faqs.json"
    data = json.loads(path.read_text())
    assert len(data) == 100
    counts = Counter(r["subject"] for r in data)
    assert set(counts.keys()) == set(EXPECTED_SUBJECTS)
    for s in EXPECTED_SUBJECTS:
        assert counts[s] == 10


def test_academic_dataset_records_validate():
    path = Path(__file__).resolve().parents[2] / "data" / "academic_faqs.json"
    data = json.loads(path.read_text())
    assert validate_dataset(data) == []
    for rec in data:
        assert validate_record(rec) == []
