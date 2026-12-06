from datetime import timedelta

import pytest

import click
from click.testing import CliRunner


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("90s", timedelta(seconds=90)),
        ("2h30m", timedelta(hours=2, minutes=30)),
        ("1.5h", timedelta(hours=1, minutes=30)),
        ("1d 2h", timedelta(days=1, hours=2)),
        ("500ms", timedelta(milliseconds=500)),
        ("1w", timedelta(weeks=1)),
        ("  45M ", timedelta(minutes=45)),
        ("30s1m", timedelta(minutes=1, seconds=30)),
    ],
)
def test_duration_parses(text, expected):
    assert click.DURATION.convert(text, None, None) == expected


@pytest.mark.parametrize(
    "text", ["", "abc", "1h1h", "-5s", "5", "5x", "1.h", "h", "1h 30"]
)
def test_duration_rejects_invalid(text):
    with pytest.raises(click.BadParameter) as exc_info:
        click.DURATION.convert(text, None, None)

    assert exc_info.value.message == f"{text.strip()!r} is not a valid duration."


def test_duration_passes_timedelta_through():
    value = timedelta(minutes=3)
    assert click.DURATION.convert(value, None, None) == value


def test_duration_name_and_info_dict():
    assert click.DURATION.name == "duration"
    assert isinstance(click.DURATION, click.Duration)
    assert click.DURATION.to_info_dict() == {
        "param_type": "Duration",
        "name": "duration",
        "min": None,
        "max": None,
    }


def test_duration_min_max():
    limited = click.Duration(min=timedelta(minutes=1), max=timedelta(hours=1))
    assert limited.convert("10m", None, None) == timedelta(minutes=10)
    assert limited.convert("1m", None, None) == timedelta(minutes=1)
    assert limited.convert("1h", None, None) == timedelta(hours=1)

    with pytest.raises(click.BadParameter) as exc_info:
        limited.convert("30s", None, None)

    assert exc_info.value.message == "'30s' is shorter than the minimum of 0:01:00."

    with pytest.raises(click.BadParameter) as exc_info:
        limited.convert("2h", None, None)

    assert exc_info.value.message == "'2h' is longer than the maximum of 1:00:00."
    assert limited.to_info_dict()["min"] == 60.0
    assert limited.to_info_dict()["max"] == 3600.0


def test_duration_as_option_type():
    @click.command()
    @click.option("--timeout", type=click.DURATION, default="30s")
    def cli(timeout):
        click.echo(repr(timeout.total_seconds()))

    runner = CliRunner()
    assert runner.invoke(cli, []).output == "30.0\n"
    assert runner.invoke(cli, ["--timeout", "2m"]).output == "120.0\n"

    result = runner.invoke(cli, ["--timeout", "soon"])
    assert result.exit_code == 2
    assert "Invalid value for '--timeout': 'soon' is not a valid duration." in (
        result.output
    )


def test_duration_in_envvar_and_default_timedelta():
    @click.command()
    @click.option(
        "--wait",
        type=click.DURATION,
        envvar="TASK_WAIT",
        default=timedelta(seconds=5),
    )
    def cli(wait):
        click.echo(str(wait))

    runner = CliRunner()
    assert runner.invoke(cli, []).output == "0:00:05\n"
    assert runner.invoke(cli, [], env={"TASK_WAIT": "1h"}).output == "1:00:00\n"
