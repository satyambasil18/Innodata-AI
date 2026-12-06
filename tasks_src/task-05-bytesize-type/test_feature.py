import pytest

import click
from click.testing import CliRunner


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("0", 0),
        ("512", 512),
        ("512b", 512),
        ("10k", 10 * 1024),
        ("10K", 10 * 1024),
        ("1m", 1024**2),
        ("2g", 2 * 1024**3),
        ("1t", 1024**4),
        ("1KiB", 1024),
        ("1.5MiB", int(1.5 * 1024**2)),
        ("3 GiB", 3 * 1024**3),
        ("1KB", 1000),
        ("2MB", 2_000_000),
        ("1.5gb", 1_500_000_000),
        ("1TB", 10**12),
        (" 7 kb ", 7000),
        ("0.9b", 0),
    ],
)
def test_parses(text, expected):
    assert click.BYTESIZE.convert(text, None, None) == expected


@pytest.mark.parametrize("text", ["", "k", "-1", "1x", "1 kk", "1.k", "ten", "1kib2"])
def test_rejects(text):
    with pytest.raises(click.BadParameter) as exc_info:
        click.BYTESIZE.convert(text, None, None)

    assert exc_info.value.message == f"{text.strip()!r} is not a valid size."


def test_int_passthrough():
    assert click.BYTESIZE.convert(2048, None, None) == 2048


def test_min_max():
    limited = click.ByteSize(min=1024, max=1024**2)
    assert limited.convert("1k", None, None) == 1024
    assert limited.convert("1m", None, None) == 1024**2

    with pytest.raises(click.BadParameter) as exc_info:
        limited.convert("1b", None, None)

    assert exc_info.value.message == (
        "'1b' is smaller than the minimum of 1024 bytes."
    )

    with pytest.raises(click.BadParameter) as exc_info:
        limited.convert("2m", None, None)

    assert exc_info.value.message == (
        "'2m' is larger than the maximum of 1048576 bytes."
    )


def test_name_repr_and_info_dict():
    assert click.BYTESIZE.name == "bytesize"
    assert repr(click.BYTESIZE) == "BYTESIZE"
    assert click.ByteSize(min=1, max=9).to_info_dict() == {
        "param_type": "ByteSize",
        "name": "bytesize",
        "min": 1,
        "max": 9,
    }


def test_as_option_type():
    @click.command()
    @click.option("--limit", type=click.BYTESIZE, default="1k")
    def cli(limit):
        click.echo(limit)

    runner = CliRunner()
    assert runner.invoke(cli, []).output == "1024\n"
    assert runner.invoke(cli, ["--limit", "2KB"]).output == "2000\n"
    result = runner.invoke(cli, ["--limit", "lots"])
    assert result.exit_code == 2
    assert "Invalid value for '--limit': 'lots' is not a valid size." in result.output


@pytest.mark.parametrize(
    ("size", "binary", "expected"),
    [
        (0, True, "0 B"),
        (999, True, "999 B"),
        (1023, True, "1023 B"),
        (1024, True, "1 KiB"),
        (1536, True, "1.5 KiB"),
        (1024**2, True, "1 MiB"),
        (5 * 1024**3, True, "5 GiB"),
        (1024**4, True, "1 TiB"),
        (1000, False, "1 KB"),
        (1500, False, "1.5 KB"),
        (999, False, "999 B"),
        (2_500_000, False, "2.5 MB"),
        (10**15, False, "1000 TB"),
    ],
)
def test_format_bytes(size, binary, expected):
    assert click.format_bytes(size, binary=binary) == expected


def test_format_bytes_default_is_binary_and_rejects_negative():
    assert click.format_bytes(2048) == "2 KiB"

    with pytest.raises(ValueError):
        click.format_bytes(-1)
