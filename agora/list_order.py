"""Presentation-only ordering of stored records. Never mutates the input."""
from datetime import datetime, timezone
import re
import unicodedata

ORDERS = (('Más recientes', 'new'), ('Más antiguos', 'old'),
          ('Nombre A–Z', 'az'), ('Nombre Z–A', 'za'))
TOPIC_ORDER = ('Número de tema', 'number')


def name_key(value):
    # Natural order for numbered titles; accents do not affect alphabetical
    # position. Preserve Spanish ñ between n and o.
    value = unicodedata.normalize('NFC', str(value or '').casefold()).replace('ñ', 'n\uffff')
    folded = ''.join(c for c in unicodedata.normalize('NFD', value)
                     if not unicodedata.combining(c))
    return tuple((0, int(p)) if p.isdecimal() else (1, p)
                 for p in re.split(r'(\d+)', folded))


def date_key(value):
    try:
        dt = value if isinstance(value, datetime) else datetime.fromisoformat(value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except (ValueError, TypeError, OverflowError):
        return None


def sort_records(records, order, name, stamp=lambda r: None):
    records = list(records)
    if order in ('az', 'za'):
        return sorted(records, key=lambda r: name_key(name(r)), reverse=order == 'za')
    if order not in ('new', 'old'):
        return records
    known, unknown = [], []
    for r in records:
        dt = date_key(stamp(r))
        if dt is None:
            unknown.append(r)
        else:
            known.append((dt, r))
    known.sort(key=lambda pair: pair[0], reverse=order == 'new')
    return [r for _, r in known] + unknown


def display_stamp(value):
    """Show the saved date consistently, in the computer's local time."""
    try:
        dt=value if isinstance(value,datetime) else datetime.fromisoformat(value)
        return dt.astimezone().strftime('%d/%m/%Y · %H:%M')
    except (ValueError,TypeError,OverflowError,OSError):
        return 'Fecha no disponible'
