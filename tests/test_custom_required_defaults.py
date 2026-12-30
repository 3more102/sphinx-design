"""Exercise custom aliases with defaults for mandatory directive arguments."""

from importlib.util import find_spec

from docutils import nodes
import pytest

from sphinx_design.badges_buttons import ButtonLinkDirective

MYST = pytest.param(
    "md",
    marks=pytest.mark.skipif(
        find_spec("myst_parser") is None,
        reason="myst-parser not installed",
    ),
)

CONTENT = {
    "rst": """Title
=====

.. project-link::

   Default link

.. project-link:: https://example.org/override

   Override link

.. button-link:: https://example.org/ordinary

   Ordinary link

.. project-carousel::

   .. card:: Test card

      Body
""",
    "md": """# Title

```{project-link}
Default link
```

```{project-link} https://example.org/override
Override link
```

```{button-link} https://example.org/ordinary
Ordinary link
```

````{project-carousel}
```{card} Test card
Body
```
````
""",
}


@pytest.mark.parametrize("suffix", ["rst", MYST])
def test_custom_required_argument_defaults(sphinx_builder, suffix):
    extensions = ["sphinx_design"]
    if suffix == "md":
        extensions.append("myst_parser")
    builder = sphinx_builder(
        conf_kwargs={
            "extensions": extensions,
            "sd_custom_directives": {
                "project-link": {
                    "inherit": "button-link",
                    "argument": "https://example.org/default",
                },
                "project-carousel": {"inherit": "card-carousel", "argument": "3"},
            },
        },
    )
    builder.src_path.joinpath(f"index.{suffix}").write_text(
        CONTENT[suffix], encoding="utf8"
    )
    builder.build()
    doctree = builder.get_doctree("index", post_transforms=False)
    references = {
        ref.astext(): ref.get("refuri") for ref in doctree.findall(nodes.reference)
    }
    assert references["Default link"] == "https://example.org/default"
    assert references["Override link"] == "https://example.org/override"
    assert references["Ordinary link"] == "https://example.org/ordinary"
    carousel = next(
        node
        for node in doctree.findall(nodes.container)
        if node.get("design_component") == "card-carousel"
    )
    assert "sd-card-cols-3" in carousel["classes"]
    assert ButtonLinkDirective.required_arguments == 1


def test_custom_no_default_preserves_required_argument(sphinx_builder):
    builder = sphinx_builder(
        conf_kwargs={
            "extensions": ["sphinx_design"],
            "sd_custom_directives": {"project-link": {"inherit": "button-link"}},
        },
    )
    builder.src_path.joinpath("index.rst").write_text(
        "Title\n=====\n\n.. project-link::\n\n   No target\n",
        encoding="utf8",
    )
    builder.build(assert_pass=False)
    assert "1 argument(s) required" in builder.warnings
