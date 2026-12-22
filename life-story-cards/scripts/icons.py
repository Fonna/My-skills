"""原创几何线性图标（64×64 视口，stroke=currentColor）。

全部为本项目手工绘制的简化图形，不引用任何外部图标库。
"""
from __future__ import annotations

_STYLE = 'fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"'

ICONS = {
    "sprout": (
        '<path d="M32 56V32"/><path d="M32 36c-11 0-19-7-19-18 11 0 19 7 19 18Z"/>'
        '<path d="M32 30c9 0 15-6 15-15-9 0-15 6-15 15Z"/><path d="M24 56h16"/>'
    ),
    "grain": (
        '<path d="M30 58C30 42 32 26 40 10"/>'
        '<path d="M33 46c-5-2-8-6-8-11 5 1 8 5 8 11Z"/>'
        '<path d="M35 36c5-2 8-6 8-11-5 1-8 5-8 11Z"/>'
        '<path d="M38 26c-5-2-8-6-8-11 5 1 8 5 8 11Z"/>'
        '<path d="M41 18c4-2 7-6 7-10-4 1-7 5-7 10Z"/>'
    ),
    "book": (
        '<path d="M8 14c8-3 16-3 24 2v36c-8-5-16-5-24-2Z"/>'
        '<path d="M56 14c-8-3-16-3-24 2v36c8-5 16-5 24-2Z"/>'
    ),
    "flask": (
        '<path d="M25 8h14"/><path d="M27 8v16L13 49a6 6 0 0 0 5.4 8.8h27.2A6 6 0 0 0 51 49L37 24V8"/>'
        '<path d="M20 42h24"/>'
        '<circle cx="30" cy="47" r="2" fill="currentColor" stroke="none"/>'
        '<circle cx="37" cy="50" r="1.6" fill="currentColor" stroke="none"/>'
    ),
    "medal": (
        '<circle cx="32" cy="40" r="14"/><path d="M22 9l10 15L42 9"/>'
        '<path d="M32 33l2.4 4.9 5.4.8-3.9 3.8.9 5.4-4.8-2.6-4.8 2.6.9-5.4-3.9-3.8 5.4-.8Z" '
        'fill="currentColor" stroke="none"/>'
    ),
    "globe": (
        '<circle cx="32" cy="32" r="23"/><path d="M9 32h46"/>'
        '<path d="M32 9c9 8 13 14.5 13 23S41 47 32 55c-9-8-13-14.5-13-23S23 17 32 9Z"/>'
    ),
    "heart": (
        '<path d="M32 54S9 40 9 24a11.5 11.5 0 0 1 23-3 11.5 11.5 0 0 1 23 3c0 16-23 30-23 30Z"/>'
    ),
    "sun": (
        '<circle cx="32" cy="32" r="12"/>'
        '<path d="M32 6v8M32 50v8M6 32h8M50 32h8M13.6 13.6l5.7 5.7M44.7 44.7l5.7 5.7M50.4 13.6l-5.7 5.7M19.3 44.7l-5.7 5.7"/>'
    ),
    "mountain": (
        '<path d="M5 53l17-29 11 17 8-12 18 24Z"/><circle cx="46" cy="15" r="6"/>'
    ),
    "users": (
        '<circle cx="24" cy="22" r="9"/><path d="M8 52c1-12 8-18 16-18s15 6 16 18"/>'
        '<circle cx="45" cy="24" r="7"/><path d="M42 34c7 1 12 6 13 16"/>'
    ),
    "music": (
        '<path d="M26 46V16l22-5v27"/><circle cx="20" cy="49" r="6"/><circle cx="42" cy="40" r="6"/>'
    ),
    "star": (
        '<path d="M32 7l7.6 15.4L56 24.8 43.8 36.9 46.6 54 32 46.3 17.4 54l2.8-17.1L8 24.8l16.4-2.4Z"/>'
    ),
    "calendar": (
        '<rect x="9" y="13" width="46" height="42" rx="6"/><path d="M9 25h46M22 7v10M42 7v10"/>'
        '<path d="M20 37h8M36 37h8M20 46h8"/>'
    ),
    "field": (
        '<path d="M7 46c8-6 17-6 25 0s17 6 25 0"/><path d="M7 35c8-6 17-6 25 0s17 6 25 0"/>'
        '<path d="M32 24V8"/><path d="M32 16c-6-1-9-4-10-9 6 0 9 3 10 9Z"/>'
        '<path d="M32 14c6-1 9-4 10-9-6 0-9 3-10 9Z"/>'
    ),
    "award": (
        '<circle cx="32" cy="25" r="14"/><path d="M22 37l-7 19 17-8 17 8-7-19"/><path d="M27 25l3 3 6-6"/>'
    ),
    "drop": (
        '<path d="M32 7c11 15 17 23 17 31a17 17 0 0 1-34 0c0-8 6-16 17-31Z"/>'
        '<path d="M24 40a8 8 0 0 0 5 8"/>'
    ),
    "flag": (
        '<path d="M16 58V8"/>'
        '<path d="M16 12c8-4 16-4 24 0s12 4 12 4v22s-4 0-12-4-16-4-24 0"/>'
    ),
}

ICON_NAMES = tuple(ICONS)


def svg(name: str, cls: str = "glyph") -> str:
    inner = ICONS.get(name, ICONS["star"])
    return f'<svg class="{cls}" viewBox="0 0 64 64" {_STYLE}>{inner}</svg>'
