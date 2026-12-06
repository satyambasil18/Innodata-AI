import pytest

import click
from click.testing import CliRunner


def run(inputs, **kwargs):
    @click.command()
    def cli():
        value = click.prompt("Number", type=int, **kwargs)
        click.echo(f"got {value}")

    return CliRunner().invoke(cli, input=inputs)


def test_default_behaviour_unchanged_keeps_asking():
    result = run("a\nb\nc\n4\n")
    assert result.exit_code == 0
    assert result.output.endswith("got 4\n")
    assert result.output.count("Error:") == 3


def test_success_within_budget():
    result = run("a\n5\n", max_attempts=3)
    assert result.exit_code == 0
    assert result.output.endswith("got 5\n")
    assert "Too many" not in result.output


def test_gives_up_after_max_attempts():
    result = run("a\nb\nc\n7\n", max_attempts=3)
    assert result.exit_code == 1
    assert result.output.count("is not a valid integer") == 3
    assert "Error: Too many invalid attempts (3)." in result.output
    assert "Aborted!" in result.output
    assert "got" not in result.output


def test_max_attempts_one():
    result = run("x\n1\n", max_attempts=1)
    assert result.exit_code == 1
    assert "Too many invalid attempts (1)." in result.output


def test_valid_first_try_with_max_attempts_one():
    result = run("9\n", max_attempts=1)
    assert result.exit_code == 0
    assert result.output.endswith("got 9\n")


def test_empty_input_is_not_an_attempt():
    result = run("\n\n\n5\n", max_attempts=1)
    assert result.exit_code == 0
    assert result.output.endswith("got 5\n")


def test_raises_abort_when_called_directly(monkeypatch):
    answers = iter(["x", "y"])
    monkeypatch.setattr("click.termui.visible_prompt_func", lambda _t: next(answers))
    with pytest.raises(click.Abort):
        click.prompt("N", type=int, max_attempts=2)


def test_error_goes_to_stderr_with_err_flag():
    @click.command()
    def cli():
        click.prompt("N", type=int, max_attempts=1, err=True)

    result = CliRunner().invoke(cli, input="zz\n")
    assert result.exit_code == 1
    assert "Too many invalid attempts (1)." in result.stderr


def test_choice_type_counts_attempts():
    @click.command()
    def cli():
        click.prompt("Pick", type=click.Choice(["a", "b"]), max_attempts=2)

    result = CliRunner().invoke(cli, input="x\ny\nb\n")
    assert result.exit_code == 1
    assert "Too many invalid attempts (2)." in result.output
