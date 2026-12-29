"""Scoped display-only patch; no database or financial-calculation changes."""
import hashlib
import re
from pathlib import Path

SCRIPT = "static/js/compare-tuition.js"
TEMPLATE = "templates/compare-tuition.html"
MARKER = "// Cardiff Met offer-letter deposit notice v1"
ORIGINAL_FUNCTION_SHA = 'aced3e45bbc60664af68b236d2bb6232070156992e4f77cec4b03ec8378ffcf0'
NEW_FUNCTION_SHA = '6c6ea5805b4667cd339d940d818225b154e14640049c125a32bce845dd4ee13f'
HELPER = '// Cardiff Met offer-letter deposit notice v1\nfunction cardiffMetDepositNoticeHtml(result, currency = null) {\n    if (result.university_id !== "UK018") {\n        return "";\n    }\n\n    const deposit = result.deposit_calculation || {};\n    const available = (\n        currency !== null\n        && deposit.available === true\n        && hasAmount(deposit.amount)\n        && Number(deposit.amount) >= 0\n    );\n    const amountHtml = available\n        ? `<p class="tuition-card-amount">${formatCurrency(\n            deposit.amount, String(deposit.currency || currency)\n        )}</p>`\n        : "";\n\n    const extraNote = available && deposit.note\n        ? `<p class="tuition-card-note">${escapeHtml(deposit.note)}</p>`\n        : "";\n\n    return `\n        <p class="tuition-card-label">${escapeHtml(\n            available ? deposit.label || "Deposit" : "Deposit"\n        )}</p>\n        ${amountHtml}\n        <p class="tuition-card-note" data-cardiff-met-deposit-notice="offer-letter">\n            Check your Cardiff Met offer letter for the deposit amount and payment deadline.\n        </p>\n        ${extraNote}\n    `;\n}\n\n\n'
NEW_FUNCTION = 'function createDepositHtml(result, currency) {\n    if (result.university_id === "UK018") {\n        return cardiffMetDepositNoticeHtml(result, currency);\n    }\n    const deposit = result.deposit_calculation || {};\n    const depositCurrency = String(deposit.currency || currency);\n\n    const available = (\n        deposit.available === true\n        && hasAmount(deposit.amount)\n        && Number(deposit.amount) >= 0\n    );\n\n    if (!available) {\n        return `\n            <p class="tuition-card-label">\n                ${escapeHtml(\n                    deposit.label || "Deposit assessment required"\n                )}\n            </p>\n\n            <p class="tuition-card-note">\n                ${escapeHtml(\n                    deposit.note\n                    || "Confirm deposit requirements with the university."\n                )}\n            </p>\n        `;\n    }\n\n    return `\n        <p class="tuition-card-label">\n            ${escapeHtml(\n                deposit.label || "Estimated deposit before CAS"\n            )}\n        </p>\n\n        <p class="tuition-card-amount">\n            ${formatCurrency(deposit.amount, depositCurrency)}\n        </p>\n\n        <p class="tuition-card-note">\n            ${escapeHtml(deposit.note || "")}\n        </p>\n    `;\n}\n\n\n'
CARD_ENTRY = '                ${result.university_id === "UK018" ? `\n                    <div class="tuition-card-section">\n                        ${cardiffMetDepositNoticeHtml(result)}\n                    </div>\n                ` : ""}\n\n'
LINK = '                <a class="tuition-card-link" href="${detailsUrl}">'
START = 'function createDepositHtml(result, currency) {'
NEXT = 'function createComparisonCard(result) {'
STATIC = "{% static 'js/compare-tuition.js' %}"
VERSION = '?v=cardiff-met-offer-deposit-1'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def decode(raw):
    return raw.decode('utf-8-sig').replace('\r\n','\n')


def encode(text, original):
    prefix = b'\xef\xbb\xbf' if original.startswith(b'\xef\xbb\xbf') else b''
    ending = '\r\n' if b'\r\n' in original else '\n'
    return prefix + text.replace('\n',ending).encode('utf-8')


def patch_script(raw):
    text = decode(raw)
    require(text.count(START) == text.count(NEXT) == 1,
        'The installed comparison-card functions differ; no display changes applied.')
    start, end = text.index(START), text.index(NEXT)
    function = text[start:end]
    if MARKER in text:
        require(text.count(HELPER) == 1 and text.count(CARD_ENTRY) == 1
            and hashlib.sha256(function.encode()).hexdigest() == NEW_FUNCTION_SHA,
            'The installed Cardiff Met deposit notice differs; inspect before replacing it.')
        return raw
    require(hashlib.sha256(function.encode()).hexdigest() == ORIGINAL_FUNCTION_SHA,
        'createDepositHtml has changed since the reviewed source. Keep the current file and supply it for review.')
    text = text[:start] + HELPER + NEW_FUNCTION + text[end:]
    # Insert only in the unavailable-fee branch; ordinary fee cards already call
    # createDepositHtml. Other universities keep their exact original renderer.
    card_start = text.index(NEXT)
    boundary = text.index('    const currency = String(result.currency || "GBP");',card_start)
    head = text[card_start:boundary]
    require('if (!feeIsAvailable(result)) {' in head and head.count(LINK) == 1,
        'The unavailable-fee card layout needs review; no source file was changed.')
    head = head.replace(LINK,CARD_ENTRY+LINK,1)
    text = text[:card_start] + head + text[boundary:]
    require(text.count(MARKER) == text.count(CARD_ENTRY) == 1,'Deposit notice insertion differs.')
    return encode(text,raw)


def patch_template(raw):
    text = decode(raw)
    require(text.count(STATIC) == 1,
        'The compare-tuition template static-script reference differs; no display changes applied.')
    pattern = re.escape(STATIC) + r'(?:\?v=[^"\s<>]*)?'
    updated, count = re.subn(pattern,lambda _:STATIC+VERSION,text)
    require(count == 1,'Expected one comparison-script cache version.')
    return encode(updated,raw)


def read_source(root, relative):
    root = Path(root).resolve()
    path = root / relative
    require(root in path.resolve().parents and not path.is_symlink(),
        'Comparison display source path needs review: '+relative)
    require(not any(p.is_symlink() for p in path.parents if p != root),
        'Comparison display source has a symlink parent: '+relative)
    require(path.is_file() and path.stat().st_size <= 2*1024*1024,
        'Comparison display file is missing or exceeds 2 MiB: '+relative)
    return path.read_bytes()
