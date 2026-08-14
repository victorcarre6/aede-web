from pathlib import Path

import pytest

from services.engine import Engine


class Bus:
    def publish_threadsafe(self, _event):
        pass


def test_result_can_only_be_consumed_once(tmp_path):
    result = tmp_path / "song.mp3"
    result.write_bytes(b"audio")
    engine = Engine(Bus())
    engine.jobs["job"] = {
        "status": "ready",
        "result_ready": True,
        "files": [str(result)],
    }

    assert engine.consume_result("job") == [result]
    assert engine.jobs["job"]["result_ready"] is False
    with pytest.raises(RuntimeError, match="consumed"):
        engine.consume_result("job")


def test_cleanup_erases_every_result(tmp_path):
    files = [tmp_path / "one.mp3", tmp_path / "two.mp3"]
    for item in files:
        item.write_bytes(b"audio")
    engine = Engine(Bus())
    engine.jobs["job"] = {"status": "consumed", "files": [str(p) for p in files]}

    engine.cleanup_result("job")

    assert all(not path.exists() for path in files)
    assert engine.jobs["job"]["files"] == []


def test_missing_job_is_not_a_result():
    engine = Engine(Bus())
    with pytest.raises(KeyError):
        engine.consume_result("missing")
