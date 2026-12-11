"""Turns the XML markup into a tree of Element objects.

We lean on Python's built-in xml.etree, so there is no parser to write - only
the mapping from tag names to the classes in elements.py.
"""

import xml.etree.ElementTree as ET

from .elements import ELEMENTS, RENAMED_IN_V3


class MarkupError(Exception):
    """Raised when the markup names a tag we do not know."""


def parse(markup):
    """Parse a markup string and return (root_element, app_attributes).

    The outermost tag must be <App>. Its attributes (title, width, height)
    configure the window; its children become the UI.
    """
    root = ET.fromstring(markup.strip())
    if root.tag != "App":
        raise MarkupError(f"the root tag must be <App>, got <{root.tag}>")

    children = [_build(node) for node in root]
    return children, dict(root.attrib)


def parse_file(path):
    with open(path, "r", encoding="utf-8") as handle:
        return parse(handle.read())


def _build(node):
    """Recursively turn one XML node into its Element."""
    cls = ELEMENTS.get(node.tag)
    if cls is None:
        known = ", ".join(sorted(ELEMENTS))
        raise MarkupError(f"unknown element <{node.tag}>; known elements are: {known}")

    _reject_renamed(node.tag, cls, node.attrib)

    text = (node.text or "").strip()
    children = [_build(child) for child in node]
    return cls(dict(node.attrib), text=text, children=children)


def _reject_renamed(tag, cls, attrs):
    """Refuse an attribute that was renamed, instead of quietly ignoring it.

    An unrecognised attribute does nothing, which turns a rename into a button
    that no longer responds or a checkbox that no longer starts ticked - silent
    and slow to find. Naming the replacement here turns that into one line.
    """
    renames = dict(RENAMED_IN_V3)
    renames.update(cls.RENAMED)
    for old, new in renames.items():
        if old in attrs:
            raise MarkupError(
                f'<{tag}> attribute "{old}" was renamed to "{new}" in minui '
                f'v3.0. Write {new}="{attrs[old]}" instead; see CHANGELOG.txt'
            )
