"""Grid integer options should map to actual stylesheet utility classes."""

from collections.abc import Callable
import re

import pytest

from sphinx_design.grids import gutter_option, item_columns_option, row_columns_option
from sphinx_design.shared import is_component

from .conftest import SphinxBuilder


@pytest.mark.parametrize(
    ("converter", "supplied", "canonical"),
    [
        (row_columns_option, "02", "2"),
        (row_columns_option, "+2 03 ٤ 1_0", "2 3 4 10"),
        (item_columns_option, "auto 06 +8 ١٢", "auto 6 8 12"),
        (gutter_option, "+0 01 ٢ 05", "0 1 2 5"),
        (gutter_option, "-0", "0"),
        (row_columns_option, "auto", "auto"),
        (item_columns_option, "12", "12"),
        (gutter_option, "5", "5"),
    ],
)
def test_integer_options_have_canonical_classes(
    converter: Callable[[str], list[str]], supplied: str, canonical: str
) -> None:
    """Integer spellings admitted by validation must produce canonical classes."""
    assert converter(supplied) == converter(canonical)


@pytest.mark.parametrize(
    ("converter", "invalid"),
    [
        (row_columns_option, "00"),
        (row_columns_option, "13"),
        (item_columns_option, "2.5"),
        (item_columns_option, "1 2"),
        (gutter_option, "06"),
        (gutter_option, "auto"),
    ],
)
def test_invalid_grid_numbers_still_rejected(
    converter: Callable[[str], list[str]], invalid: str
) -> None:
    with pytest.raises(ValueError):
        converter(invalid)


def test_grid_integer_classes_in_built_html(
    sphinx_builder: Callable[..., SphinxBuilder],
) -> None:
    """A real build must not silently emit class names absent from the stylesheet."""
    builder = sphinx_builder(conf_kwargs={"extensions": ["sphinx_design"]})
    builder.src_path.joinpath("index.rst").write_text(
        "Heading\n=======\n\n"
        ".. grid:: 02 +3 ٤ 05\n"
        "   :gutter: -0 01 ٢ +3\n\n"
        "   .. grid-item::\n"
        "      :columns: auto 06 +8 ١٢\n\n"
        "      First item.\n\n"
        "   .. grid-item-card:: Card\n"
        "      :columns: 03\n\n"
        "      Second item.\n",
        encoding="utf8",
    )
    builder.build()
    doctree = builder.get_doctree("index")
    row = next(doctree.findall(lambda node: is_component(node, "grid-row")))
    items = list(doctree.findall(lambda node: is_component(node, "grid-item")))
    assert len(items) == 2
    actual = [set(row["classes"]), *(set(item["classes"]) for item in items)]
    expected = [
        {*row_columns_option("2 3 4 5"), *gutter_option("0 1 2 3")},
        set(item_columns_option("auto 6 8 12")),
        set(item_columns_option("3")),
    ]
    html = (builder.out_path / "index.html").read_text(encoding="utf8")
    css = (builder.out_path / "_static" / "sphinx-design.min.css").read_text(
        encoding="utf8"
    )
    for actual_classes, expected_classes in zip(actual, expected, strict=True):
        assert expected_classes <= actual_classes
        for cls in expected_classes:
            assert cls in html
            # The base class serves the xs breakpoint; an additional xs alias
            # is emitted for legacy compatibility and has no CSS rule.
            if "-xs-" not in cls:
                assert re.search(rf"\.{re.escape(cls)}(?![\w-])", css)
