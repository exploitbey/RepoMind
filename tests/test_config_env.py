import os
from unittest.mock import patch

import pytest

import config as config_module
from config import Config


@pytest.fixture(autouse=True)
def restore_config():
    names = (
        "GITHUB_TOKEN",
        "GEMINI_API_KEY",
        "GEMINI_MODEL",
        "MAX_FILES_TO_ANALYZE",
        "MAX_FILE_SIZE_KB",
        "MAX_TOTAL_CONTENT_KB",
    )
    snapshot = {name: getattr(Config, name) for name in names}
    yield
    for name, value in snapshot.items():
        setattr(Config, name, value)


def test_load_from_env_reads_values():
    env = {
        "GITHUB_TOKEN": "ghp_test_token",
        "GEMINI_API_KEY": "AIza_test_key",
        "GEMINI_MODEL": "gemini-test-model",
        "MAX_FILES_TO_ANALYZE": "12",
        "MAX_FILE_SIZE_KB": "64",
        "MAX_TOTAL_CONTENT_KB": "512",
    }
    with (
        patch.dict(os.environ, env, clear=True),
        patch.object(config_module, "load_dotenv"),
    ):
        Config.load_from_env()

    assert Config.GITHUB_TOKEN == "ghp_test_token"
    assert Config.GEMINI_API_KEY == "AIza_test_key"
    assert Config.GEMINI_MODEL == "gemini-test-model"
    assert Config.MAX_FILES_TO_ANALYZE == 12
    assert Config.MAX_FILE_SIZE_KB == 64
    assert Config.MAX_TOTAL_CONTENT_KB == 512


def test_load_from_env_falls_back_to_defaults():
    with (
        patch.dict(os.environ, {}, clear=True),
        patch.object(config_module, "load_dotenv"),
    ):
        Config.load_from_env()

    assert Config.GITHUB_TOKEN == ""
    assert Config.GEMINI_API_KEY == ""
    assert Config.GEMINI_MODEL == "gemini-3.5-flash"
    assert Config.MAX_FILES_TO_ANALYZE == 50
    assert Config.MAX_FILE_SIZE_KB == 100
    assert Config.MAX_TOTAL_CONTENT_KB == 2000


def test_load_from_env_picks_up_changed_values():
    with (
        patch.dict(os.environ, {"MAX_FILES_TO_ANALYZE": "10"}, clear=True),
        patch.object(config_module, "load_dotenv"),
    ):
        Config.load_from_env()
        assert Config.MAX_FILES_TO_ANALYZE == 10

        os.environ["MAX_FILES_TO_ANALYZE"] = "25"
        os.environ["MAX_FILE_SIZE_KB"] = "32"
        Config.load_from_env()

    assert Config.MAX_FILES_TO_ANALYZE == 25
    assert Config.MAX_FILE_SIZE_KB == 32
