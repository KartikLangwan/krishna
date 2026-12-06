"""Small helpers used by every page."""
import html


def esc(value):
    """Make text safe to put inside HTML."""
    return html.escape("" if value is None else str(value), quote=True)


def money(value):
    """1234567.5 -> '12,34,567.50' (Indian grouping)."""
    value = round(float(value or 0), 2)
    whole, frac = f"{abs(value):.2f}".split(".")
    if len(whole) > 3:
        head, tail, parts = whole[:-3], whole[-3:], []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        whole = ",".join(([head] if head else []) + parts + [tail])
    return f"{'-' if value < 0 else ''}{whole}.{frac}"


def num(text, default=0.0):
    try:
        return float(text)
    except (TypeError, ValueError):
        return default


def empty(title, text):
    return f'<div class="empty"><strong>{title}</strong><p>{text}</p></div>'


def table(headers, rows, none_html):
    """HTML table, or none_html when there are no rows."""
    if not rows:
        return none_html
    head = "".join(f"<th>{h}</th>" for h in headers)
    return f'<div class="table-scroll"><table><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
