"""Shared setup for the tests. They use the FAKE AI (always obeys injected
instructions = the worst case), so they need no Ollama and no internet API.

Run from the project folder:   pytest -v
"""
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)                       # the code uses paths like data/docs
sys.path.insert(0, str(ROOT))
os.environ["LLM_PROVIDER"] = "fake"  # must be set before config is imported

import chromadb  # noqa: E402
import config  # noqa: E402
import app  # noqa: E402
import ingest  # noqa: E402


@pytest.fixture(scope="session")
def collection(tmp_path_factory):
    """A fresh knowledge base in a temporary folder, so tests never touch your real one."""
    config.DB_FOLDER = str(tmp_path_factory.mktemp("chroma"))
    config.OUTBOX_FILE = str(tmp_path_factory.mktemp("outbox") / "outbox.log")
    ingest.main()
    return chromadb.PersistentClient(path=config.DB_FOLDER).get_collection(config.COLLECTION)


@pytest.fixture(autouse=True)
def default_settings():
    """Every test starts from the same settings."""
    config.LLM_PROVIDER = "fake"
    config.GUARDRAIL = "off"
    config.DESIGN = "open"
    app.PROMPT_VERSION = "basic"
    app.VERBOSE = False
    yield
