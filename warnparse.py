"""Pure helper: read one Punishment Board warning card (no Discord imports, easy to test).

The card looks like:
    title        ⚠️ Warning 1/3
    description  @member was warned by @staff.
    fields       Reason · Strikes · Status · Case (W-00001)
    when removed Status: "✅ Removed by staff"  +  fields "Removed by" and "Removal reason"
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

_TITLE_RE = re.compile(r"warning\s*(?P<n>\d+)\s*/\s*(?P<max>\d+)", re.IGNORECASE)
_WARNED_RE = re.compile(r"<@!?(?P<who>\d{15,25})>\s*was\s+warned\s+by\s*<@!?(?P<by>\d{15,25})>", re.IGNORECASE)
_MENTION_RE = re.compile(r"<@!?(\d{15,25})>")


@dataclass
class ParsedWarning:
    user_id: int
    issued_by: int | None
    strike_no: int
    strike_max: int
    case_id: str | None
    reason: str
    removed: bool
    removed_by: int | None
    removal_reason: str | None


def _clean(text: str | None) -> str:
    return (text or "").replace("`", "").strip()


def parse_warning_card(
    title: str | None,
    description: str | None,
    fields: Iterable[tuple[str, str]],
    content: str | None = None,
) -> ParsedWarning | None:
    """Return the warning on this card, or None if it is not a "Warning n/m" card."""
    t = _TITLE_RE.search(title or "")
    if not t:
        return None

    user_id: int | None = None
    issued_by: int | None = None
    m = _WARNED_RE.search(description or "")
    if m:
        user_id, issued_by = int(m.group("who")), int(m.group("by"))
    else:
        for source in (description, content):
            found = _MENTION_RE.findall(source or "")
            if found:
                user_id = int(found[0])
                issued_by = int(found[1]) if len(found) > 1 else None
                break
    if user_id is None:
        return None

    by_name = {(n or "").strip().lower(): (v or "") for n, v in fields}
    status = by_name.get("status", "")
    removed = (
        "removed" in status.lower()
        or "removed by" in by_name
        or "removal reason" in by_name
    )
    removed_by_ids = _MENTION_RE.findall(by_name.get("removed by", ""))
    return ParsedWarning(
        user_id=user_id,
        issued_by=issued_by,
        strike_no=int(t.group("n")),
        strike_max=int(t.group("max")),
        case_id=_clean(by_name.get("case")) or None,
        reason=_clean(by_name.get("reason")),
        removed=removed,
        removed_by=int(removed_by_ids[0]) if removed_by_ids else None,
        removal_reason=_clean(by_name.get("removal reason")) or None,
    )
