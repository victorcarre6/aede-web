import config


def test_build_downloader_options_forces_flags():
    opts = config.build_downloader_options()
    assert opts["simple_tui"] is True
    assert opts["load_config"] is False
    assert opts["output"].endswith(config.DEFAULT_OUTPUT_TEMPLATE)
    assert str(config.DOWNLOAD_DIR) in opts["output"]
    assert opts["format"] == "mp3"
    assert opts["bitrate"] == "128k"


def test_runtime_paths_are_temporary():
    assert str(config.DOWNLOAD_DIR).startswith("/tmp/")
