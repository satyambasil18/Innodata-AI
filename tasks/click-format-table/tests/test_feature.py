import click


def test_basic_alignment_without_headers():
    out = click.format_table([["a", "bbb"], ["cc", "d"]])
    assert out == "a   bbb\ncc  d"


def test_headers_get_a_rule():
    out = click.format_table([["apple", 3], ["fig", 12]], headers=["name", "qty"])
    assert out.split("\n") == [
        "name   qty",
        "-----  ---",
        "apple  3",
        "fig    12",
    ]


def test_right_alignment_and_default_left():
    out = click.format_table(
        [["a", 1], ["bb", 100]], headers=["k", "v"], align=["l", "r"]
    )
    assert out.split("\n") == [
        "k     v",
        "--  ---",
        "a     1",
        "bb  100",
    ]


def test_align_shorter_than_columns_defaults_to_left():
    out = click.format_table([["a", "b", "c"], ["dd", "ee", "ff"]], align=["r"])
    assert out.split("\n") == [" a  b   c", "dd  ee  ff"]


def test_padding():
    assert click.format_table([["a", "b"]], padding=4) == "a    b"
    assert click.format_table([["a", "b"]], padding=1) == "a b"


def test_short_rows_are_padded_and_trailing_space_stripped():
    out = click.format_table([["a", "b", "c"], ["x"]])
    assert out.split("\n") == ["a  b  c", "x"]


def test_ansi_does_not_affect_widths():
    red = click.style("hi", fg="red")
    out = click.format_table([[red, "1"], ["longer", "2"]])
    lines = out.split("\n")
    assert click.unstyle(lines[0]) == "hi      1"
    assert lines[1] == "longer  2"
    assert lines[0].startswith(red)


def test_empty_inputs():
    assert click.format_table([]) == ""
    assert click.format_table([], headers=["a", "b"]) == "a  b\n-  -"


def test_cells_are_stringified():
    assert click.format_table([[None, 1.5, True]]) == "None  1.5  True"


def test_headers_only_wider_than_body():
    out = click.format_table([["1"]], headers=["identifier"])
    assert out.split("\n") == ["identifier", "----------", "1"]


def test_importable_from_formatting_module():
    from click.formatting import format_table

    assert format_table is click.format_table
