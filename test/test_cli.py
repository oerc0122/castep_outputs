"""Test CLI globbing works."""

from pathlib import Path

import pytest

from castep_outputs.cli.args import parse_args


@pytest.fixture
def tmp_err_file(tmp_path: Path) -> Path:
    file = tmp_path / "runs" / "sample.0001.err"
    file.parent.mkdir()
    file.touch()

    yield tmp_path


def test_inc_err_in_dir(monkeypatch, tmp_err_file: Path):

    monkeypatch.chdir(tmp_err_file / "runs")

    args = parse_args(raw_args=["--inc-err", "sample"])

    assert set(args.err) == {"sample.0001.err"}


def test_inc_err_abs(monkeypatch, tmp_err_file: Path):

    monkeypatch.chdir(tmp_err_file / "runs")

    args = parse_args(raw_args=["--inc-err", str(Path.cwd() / "sample")])

    assert set(args.err) == {str(tmp_err_file / "runs" / "sample.0001.err")}


@pytest.mark.parametrize(
    "arg",
    [
        "runs/sample",
        "runs/sample.0001.err",
    ],
)
def test_inc_err_base(monkeypatch, tmp_err_file: Path, arg: str):
    monkeypatch.chdir(tmp_err_file)

    args = parse_args(raw_args=["--inc-err", arg])

    assert set(args.err) == {"runs/sample.0001.err"}
