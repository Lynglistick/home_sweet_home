import json
import logging

from app.core.logger import JSONFormatter


def test_json_formatter_emits_valid_json_line():
    record = logging.LogRecord("test", logging.INFO, "", 0, "prediction", (), None)
    record.extra_data = {"trace_id": "abc-123", "source": "model"}
    parsed = json.loads(JSONFormatter().format(record))
    assert parsed["message"] == "prediction"
    assert parsed["trace_id"] == "abc-123"
    assert parsed["source"] == "model"
