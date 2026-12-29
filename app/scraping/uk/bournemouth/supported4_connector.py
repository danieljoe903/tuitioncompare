"""Install the September comparison guard before the Bournemouth January guard."""
import ast
from pathlib import Path

from app.scraping.uk.bournemouth.september35_connector import BLOCK as ANCHOR

BLOCK = '''        # Bournemouth supported4 comparison v1
        if university_id == "UK014" and course.pk in {"C_UK014_13", "C_UK014_28", "C_UK014_33", "C_UK014_86"}:
            from app.scraping.uk.bournemouth.supported4_guard import comparison_result as supported4_result
            results.append(supported4_result(course, request, unavailable))
            continue

'''


def patch(raw):
    text = raw.decode('utf-8')
    normal = text.lstrip('\ufeff').replace('\r\n', '\n')
    tree = ast.parse(normal)
    if normal.count(ANCHOR) != 1:
        raise ValueError('Expected the installed Bournemouth January3 comparison adapter.')
    view = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'compare_tuition']
    line = normal[:normal.index(ANCHOR)].count('\n') + 1
    if len(view) != 1 or not view[0].lineno < line <= view[0].end_lineno:
        raise ValueError('The Bournemouth January3 anchor must be inside the comparison view.')
    if normal.count(BLOCK) == 1 and BLOCK + ANCHOR in normal:
        return raw
    if 'Bournemouth supported4 comparison' in normal:
        raise ValueError('A partial or duplicate Bournemouth hold requires review.')
    ending = '\r\n' if '\r\n' in text else '\n'
    anchor = ANCHOR.replace('\n', ending)
    block = BLOCK.replace('\n', ending)
    if text.count(anchor) != 1:
        raise ValueError('Mixed line endings in the comparison anchor.')
    updated = text.replace(anchor, block + anchor, 1)
    ast.parse(updated.lstrip('\ufeff'))
    return updated.encode('utf-8')


def connected(root):
    raw = (Path(root) / 'app/views.py').read_bytes()
    return BLOCK in raw.decode('utf-8-sig').replace('\r\n', '\n') and patch(raw) == raw
