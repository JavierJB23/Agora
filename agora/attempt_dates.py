"""Actual exam date, independent of persistence and solution templates."""
from datetime import date, datetime, time

def performed_value(payload):
    value=payload.get('performed_on')
    try:
        if isinstance(value,str) and date.fromisoformat(value).isoformat()==value:
            return value
    except ValueError:
        pass
    return None

def effective_stamp(saved,payload):
    actual=performed_value(payload)
    if actual:
        return datetime.combine(date.fromisoformat(actual),time.min).astimezone()
    return datetime.fromisoformat(saved).astimezone()

def history_date(saved,payload,short=False):
    actual=performed_value(payload)
    if actual:
        return date.fromisoformat(actual).strftime('%d/%m/%Y')
    dt=datetime.fromisoformat(saved).astimezone()
    return 'Sin fecha' if short else 'Sin fecha · guardado: '+dt.strftime('%d/%m/%Y · %H:%M')
