"""THE ONESIDE look: red side bar, skull header, ◆ titles and a branded footer."""
from __future__ import annotations

import functools

BRAND = "THE ONESIDE"
HEADER = f"☠️ {BRAND}"
RED = 0xB80F1E


def style(embed, *, keep_author: bool = False):
    """Apply the theme to one embed. Safe to call twice."""
    embed.color = RED
    if embed.title and not embed.title.startswith("◆"):
        embed.title = f"◆ {embed.title}"[:256]
    if not (keep_author and embed.author and getattr(embed.author, "name", embed.author)):
        embed.set_author(name=HEADER)
    footer = embed.footer
    note = footer if isinstance(footer, str) else getattr(footer, "text", None)
    if not (note and note.startswith(BRAND)):
        embed.set_footer(text=f"{BRAND} • {note}" if note else BRAND)
    return embed


def themed(builder=None, *, keep_author: bool = False):
    """Decorator for builders that return an embed or a list of embeds."""
    def wrap(fn):
        @functools.wraps(fn)
        def inner(*args, **kwargs):
            out = fn(*args, **kwargs)
            for embed in out if isinstance(out, list) else [out]:
                style(embed, keep_author=keep_author)
            return out
        return inner
    return wrap(builder) if builder else wrap
