"""Active training time, independent of the wall clock and screen redraws."""
from time import monotonic_ns


def recorded_ms(payload):
    value=payload.get('elapsed_ms')
    return value if type(value) is int and value>=0 else None


def duration_text(payload):
    value=recorded_ms(payload)
    if value is None:
        return 'No registrado'
    seconds=value//1000
    h,rem=divmod(seconds,3600)
    m,s=divmod(rem,60)
    return f'{h:02d}:{m:02d}:{s:02d}'


class TrainingClock:
    def __init__(self,payload,now=None):
        self.now=now or monotonic_ns
        self.total_ns=(recorded_ms(payload) or 0)*1_000_000
        self.manual_paused=bool(payload.get('clock_paused',False))
        self.started=None
        if not self.manual_paused:
            self.resume()

    @property
    def running(self):
        return self.started is not None

    @property
    def elapsed_ms(self):
        return (self.total_ns+(max(0,self.now()-self.started) if self.running else 0))//1_000_000

    def suspend(self):
        if self.running:
            self.total_ns+=max(0,self.now()-self.started)
            self.started=None

    def resume(self):
        if not self.running:
            self.started=self.now()

    def toggle(self):
        if self.running:
            self.suspend()
            self.manual_paused=True
        else:
            self.manual_paused=False
            self.resume()

    def snapshot(self,payload):
        payload['elapsed_ms']=self.elapsed_ms
        payload['clock_paused']=self.manual_paused
