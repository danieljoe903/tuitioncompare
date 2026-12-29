"""Recognize the original BNU hold and the reviewed fee display adapter."""
import ast
from pathlib import Path

from app.scraping.uk.bnu.pgt12_import import IDS

# Use the existing Bournemouth hold in the installed comparison loop.
ANCHOR = "        # Bournemouth January3 metadata review hold v1\n"
MARKER = "        # BNU postgraduate12 applicant scope hold v1\n"
BLOCK = (
    MARKER
    + '        if university_id == "UK016" and course.pk in {\n'
    + "".join(f'                "{course_id}",\n' for course_id in sorted(IDS))
    + '        }:\n'
    + '            results.append(unavailable("Confirm the BNU application route and offer before comparing this fee."))\n'
    + '            continue\n\n'
)


def patch(raw):
    text = raw.decode("utf-8")
    normal = text.lstrip("\ufeff").replace("\r\n", "\n")
    tree = ast.parse(normal)
    views = [node for node in tree.body
             if isinstance(node, ast.FunctionDef) and node.name == "compare_tuition"]
    if len(views) != 1 or normal.count(ANCHOR) != 1:
        raise ValueError("Expected the installed Bournemouth hold inside compare_tuition.")
    view = views[0]
    anchor_line = normal[:normal.index(ANCHOR)].count("\n") + 1
    if not view.lineno < anchor_line < view.end_lineno:
        raise ValueError("The comparison hold anchor is outside compare_tuition.")
    if not any(isinstance(node, ast.For) and node.lineno < anchor_line < node.end_lineno
               for node in ast.walk(view)):
        raise ValueError("The comparison hold anchor is outside the course loop.")
    bnu_literals = sum(isinstance(node, ast.Constant) and node.value == "UK016"
                       for node in ast.walk(view))
    if normal.count(BLOCK) == 1 and BLOCK + ANCHOR in normal and bnu_literals == 1:
        return raw
    if MARKER in normal or bnu_literals:
        raise ValueError("An existing BNU comparison rule requires manual review.")
    ending = "\r\n" if "\r\n" in text else "\n"
    anchor = ANCHOR.replace("\n", ending)
    if text.count(anchor) != 1:
        raise ValueError("Unexpected line endings in the comparison hold anchor.")
    updated = text.replace(anchor, BLOCK.replace("\n", ending) + anchor, 1)
    compile(updated.lstrip("\ufeff"), "app/views.py", "exec")
    return updated.encode("utf-8")


def installed(root):
    raw = (Path(root) / "app/views.py").read_bytes()
    from app.scraping.uk.bnu.pgt12_public_comparison import display_installed

    return display_installed(raw) or patch(raw) == raw
