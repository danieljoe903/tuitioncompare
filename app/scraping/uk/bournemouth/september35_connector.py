"""Install the September comparison guard before the Bournemouth January guard."""
import ast
from pathlib import Path

from app.scraping.uk.bournemouth.connector import BLOCK as ANCHOR

BLOCK = '''        # Bournemouth September45 guarded comparison v1
        if university_id == "UK014" and course.pk in {
                "C_BOU014_01", "C_UK014_04", "C_UK014_06", "C_UK014_07", "C_UK014_09",
                "C_UK014_12", "C_UK014_14", "C_UK014_15", "C_UK014_16", "C_UK014_19",
                "C_UK014_21", "C_UK014_22", "C_UK014_23", "C_UK014_24", "C_UK014_25",
                "C_UK014_26", "C_UK014_27", "C_UK014_28", "C_UK014_29", "C_UK014_32",
                "C_UK014_33", "C_UK014_35", "C_UK014_36", "C_UK014_38", "C_UK014_42",
                "C_UK014_45", "C_UK014_48", "C_UK014_49", "C_UK014_50", "C_UK014_51",
                "C_UK014_52", "C_UK014_53", "C_UK014_54", "C_UK014_58", "C_UK014_59",
                "C_UK014_60", "C_UK014_61", "C_UK014_63", "C_UK014_64", "C_UK014_65",
                "C_UK014_78", "C_UK014_84", "C_UK014_85", "C_UK014_86", "C_UK014_87",
        }:
            from app.scraping.uk.bournemouth.guarded_september35 import comparison_result as bournemouth_result
            results.append(bournemouth_result(course, request, unavailable))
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
    if 'Bournemouth September45 guarded comparison' in normal:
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
