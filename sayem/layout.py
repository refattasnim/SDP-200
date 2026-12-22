# layout.py - header, footer, icons, small form helpers
# Every function returns HTML text, which is joined into the final page.
import os
import sys
from datetime import date
from html import escape

ICONS = {
    'home': '<path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/>',
    'plane': '<line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/>',
    'search': '<circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>',
    'exit': '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/>',
    'printer': '<polyline points="6 9 6 2 18 2 18 9"/><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="8"/>',
    'pin': '<path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/>',
    'brief': '<rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/>',
    'arrow-right': '<line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/>',
    'arrow-left': '<line x1="19" y1="12" x2="5" y2="12"/><polyline points="12 19 5 12 12 5"/>',
    'bus': '<rect x="3" y="3" width="18" height="15" rx="3"/><line x1="3" y1="11" x2="21" y2="11"/><line x1="7" y1="18" x2="7" y2="21"/><line x1="17" y1="18" x2="17" y2="21"/><circle cx="7.5" cy="14.5" r="1"/><circle cx="16.5" cy="14.5" r="1"/>',
    'train': '<rect x="5" y="2" width="14" height="16" rx="3"/><line x1="5" y1="11" x2="19" y2="11"/><circle cx="9" cy="14.5" r="1"/><circle cx="15" cy="14.5" r="1"/><line x1="8" y1="22" x2="10" y2="18"/><line x1="16" y1="22" x2="14" y2="18"/>',
    'airplane': '<path d="M17.8 19.2 16 11l3.5-3.5C21 6 21.5 4 21 3c-1-.5-3 0-4.5 1.5L13 8 4.8 6.2c-.5-.1-.9.1-1.1.5l-.3.5c-.2.5-.1 1 .3 1.3L9 12l-2 3H4l-1 1 3 2 2 3 1-1v-3l3-2 3.5 5.3c.3.4.8.5 1.3.3l.5-.2c.4-.3.6-.7.5-1.2z"/>',
    'hotel': '<path d="M3 21V7a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v14"/><path d="M15 11h4a2 2 0 0 1 2 2v8"/><line x1="2" y1="21" x2="22" y2="21"/><line x1="8" y1="9" x2="10" y2="9"/><line x1="8" y1="13" x2="10" y2="13"/>',
    'minus': '<line x1="5" y1="12" x2="19" y2="12"/>',
    'plus': '<line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>',
    'tick': '<polyline points="20 6 9 17 4 12"/>',
    'check': '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>',
}


def h(text):
    """Make text safe inside HTML (stops XSS)."""
    return escape('' if text is None else str(text), quote=True)


def ico(name, size=20):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')


def header_html(title, active='', subtitle='', body_class=''):
    menu = {'dash': ('menu', 'home', 'Dashboard'),
            'book': ('book', 'plane', 'Book Travel'),
            'view': ('view', 'search', 'View Booking')}
    # Inside the .exe, the bundled files are unpacked into sys._MEIPASS
    base = getattr(sys, '_MEIPASS', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    css = os.path.join(base, 'sayem', 'static', 'style.css')
    links = ''.join(
        f'<a{" class=" + chr(34) + "on" + chr(34) if key == active else ""} href="/?go={go}">'
        f'{ico(icon, 17)}{label}</a>'
        for key, (go, icon, label) in menu.items())
    return (
        '<!DOCTYPE html><html><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{h(title)} - Travel Agency</title>'
        '<link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@700;800&family=Poppins:wght@500;600&display=swap" rel="stylesheet">'
        f'<link rel="stylesheet" href="static/style.css?v={int(os.path.getmtime(css))}">'
        f'</head><body class="site{" " + h(body_class) if body_class else ""}">'
        '<div class="topnav noprint">'
        '<a class="tb" href="/?go=menu"><span class="mk">T</span><span class="wm">Travel<b>Agency</b></span></a>'
        f'<nav>{links}</nav></div>'
        f'<div class="hero noprint"><h1>{h(title)}</h1>'
        + (f'<p>{h(subtitle)}</p>' if subtitle else '')
        + '</div><div class="page">')


def footer_html():
    return (f'</div><div class="sitefoot noprint">&copy; {date.today().year} Travel Agency. '
            'All rights reserved.</div></body></html>')


def card(heading, sub=''):
    """Opens a white card; the caller adds '</div>'."""
    return f'<div class="card"><h3>{h(heading)}</h3>' + (f'<p class="hint">{h(sub)}</p>' if sub else '')


def ask(question, hint='', kind='text', value='', example='', extra_attr=''):
    title = f' title="Example: {h(example)}"' if example else ''
    return (f'<form method="post"><label class="q">{h(question)}'
            f'<input type="{kind}" name="v" value="{h(value)}"{title}{extra_attr} autofocus autocomplete="off">'
            '</label>'
            + (f'<p class="stepno">{h(hint)}</p>' if hint else '')
            + f'<button class="btn ir">Next {ico("arrow-right", 16)}</button></form>')