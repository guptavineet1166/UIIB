from uiib.validate import validate_record


def valid_record():
    return {
        "uiib_schema_version": "0.1.0",
        "record_id": "example-001",
        "input": {"text": "Example user input"},
        "interpretations": [{"intent_text": "Understand the user's request", "source_label": "source label"}],
        "provenance": {
            "source_name": "fixture",
            "source_record_id": "fixture-001",
            "source_uri": "https://example.org/data",
            "source_revision": "test-revision",
            "licence": {"identifier": None, "evidence_uri": None, "status": "unknown"},
            "source_metadata": {}
        },
        "transformation": {
            "adapter_name": "fixture",
            "adapter_version": "0.0.0",
            "mapping_notes": [],
            "lossiness": "not_assessed",
            "unmapped_fields": []
        }
    }


def test_valid_record_passes():
    assert validate_record(valid_record()) == []


def test_missing_provenance_is_rejected():
    record = valid_record()
    del record["provenance"]["source_record_id"]
    assert validate_record(record)
