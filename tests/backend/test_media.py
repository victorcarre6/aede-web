from services import media


def test_audio_mime(tmp_path):
    assert media.audio_mime(tmp_path / "x.mp3") == "audio/mpeg"
    assert media.audio_mime(tmp_path / "x.flac") == "audio/flac"
