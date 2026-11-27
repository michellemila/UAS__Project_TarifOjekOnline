import re

from django import template
from django.utils.html import escape
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter
def md(teks):
    """Escape HTML lalu ubah **tebal** dan baris baru (aman dari XSS)."""
    aman = escape(teks or "")
    aman = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", aman)
    return mark_safe(aman.replace("\n", "<br>"))
