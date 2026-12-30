"""Run: python -m pytest tests/test_file_io_nodes.py --import-mode=importlib --rootdir=tests --confcutdir=tests"""
import base64
import importlib.util
import os
import sys
import types
from pathlib import Path

import pytest

DATA = base64.b64encode(b"data").decode()


@pytest.fixture
def output(tmp_path, monkeypatch):
    folder = tmp_path / "output"
    folder.mkdir()
    paths = types.SimpleNamespace(get_output_directory=lambda: str(folder), get_input_directory=lambda: str(tmp_path))
    monkeypatch.setitem(sys.modules, "folder_paths", paths)
    monkeypatch.setitem(sys.modules, "nodes", types.ModuleType("nodes"))
    return folder


@pytest.fixture
def save(output):
    spec = importlib.util.spec_from_file_location("file_io_nodes", Path(__file__).parents[1] / "file_io_nodes.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return lambda name, extension="zip": module.Base64ToFileSaver().save_file(DATA, name, extension)[0]


def test_saves_and_numbers_the_next_file(output, save):
    assert save("a") == str(output / "a.zip")
    assert save("a") == str(output / "a_1.zip")
    assert save("a", ".tar.gz") == str(output / "a.tar.gz")
    assert (output / "a_1.zip").read_bytes() == b"data"


def test_saves_in_an_existing_subfolder(output, save):
    (output / "sub").mkdir()
    assert save("sub/a") == str(output / "sub" / "a.zip")


def test_name_must_stay_in_the_output_folder(tmp_path, output, save):
    (output / "link").symlink_to(tmp_path, target_is_directory=True)
    before = sorted(tmp_path.rglob("*"))
    for name in ("../a", str(tmp_path / "a"), "link/a", "../output_other/a", ""):
        with pytest.raises(ValueError):
            save(name)
    assert sorted(tmp_path.rglob("*")) == before


def test_does_not_write_through_a_link(tmp_path, output, save):
    (output / "a.zip").symlink_to(tmp_path / "elsewhere")
    assert save("a") == str(output / "a_1.zip")
    assert not os.path.exists(tmp_path / "elsewhere")


@pytest.mark.parametrize("extension", ["", ".", "a/b", "zip/../../a", "a b", "zip\n"])
def test_extension_must_be_plain(output, save, extension):
    if extension == "zip\n":
        assert save("a", extension) == str(output / "a.zip")
        return
    with pytest.raises(ValueError):
        save("a", extension)
    assert list(output.iterdir()) == []
