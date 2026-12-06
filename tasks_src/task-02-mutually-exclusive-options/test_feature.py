import pytest

import click
from click.testing import CliRunner


def make_cli(both=True):
    @click.command()
    @click.option("--json", "as_json", is_flag=True, mutually_exclusive=["as_yaml"])
    @click.option(
        "--yaml",
        "as_yaml",
        is_flag=True,
        mutually_exclusive=["as_json"] if both else [],
    )
    @click.option("--name", default="x")
    def cli(as_json, as_yaml, name):
        click.echo(f"json={as_json} yaml={as_yaml} name={name}")

    return cli


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        ([], "json=False yaml=False name=x\n"),
        (["--json"], "json=True yaml=False name=x\n"),
        (["--yaml", "--name", "n"], "json=False yaml=True name=n\n"),
    ],
)
def test_single_use_is_fine(args, expected):
    result = CliRunner().invoke(make_cli(), args)
    assert result.exit_code == 0
    assert result.output == expected


@pytest.mark.parametrize("args", [["--json", "--yaml"], ["--yaml", "--json"]])
def test_conflict_is_a_usage_error_in_either_order(args):
    result = CliRunner().invoke(make_cli(), args)
    assert result.exit_code == 2
    assert "cannot be used together with" in result.output
    assert "'--json'" in result.output
    assert "'--yaml'" in result.output


def test_one_sided_declaration_is_enough():
    cli = make_cli(both=False)
    for args in (["--json", "--yaml"], ["--yaml", "--json"]):
        result = CliRunner().invoke(cli, args)
        assert result.exit_code == 2, args
        assert "cannot be used together with" in result.output


def test_error_message_text():
    result = CliRunner().invoke(make_cli(both=False), ["--yaml", "--json"])
    assert "Error: Option '--json' cannot be used together with '--yaml'." in (
        result.output
    )


def test_string_is_accepted_for_a_single_name():
    @click.command()
    @click.option("--a", is_flag=True, mutually_exclusive="b")
    @click.option("--b", is_flag=True)
    def cli(a, b):
        pass

    assert CliRunner().invoke(cli, ["--a", "--b"]).exit_code == 2
    assert CliRunner().invoke(cli, ["--a"]).exit_code == 0


def test_defaults_and_envvars_do_not_count_as_given():
    @click.command()
    @click.option("--a", is_flag=True, mutually_exclusive=["b"])
    @click.option("--b", default="dflt", envvar="CLICK_TEST_B")
    def cli(a, b):
        click.echo(f"{a} {b}")

    runner = CliRunner()
    assert runner.invoke(cli, ["--a"]).output == "True dflt\n"
    assert runner.invoke(cli, ["--a"], env={"CLICK_TEST_B": "e"}).output == (
        "True e\n"
    )


def test_attribute_is_stored_and_defaults_to_empty():
    plain = click.Option(["--x"])
    assert plain.mutually_exclusive == ()
    assert click.Option(["--x"], mutually_exclusive=["y", "z"]).mutually_exclusive == (
        "y",
        "z",
    )
    assert click.Option(["--x"], mutually_exclusive="y").mutually_exclusive == ("y",)
