"""Per-gateway counter deltas. Never forward /proc content or player metadata."""
from pathlib import Path
import re
import threading
import time


def used(total, free):
    if all(type(x) in (float,int) for x in (free,total)) and total > 0 and 0 <= free <= total:
        return round(100*(total-free)/total,1)


class Health:
    def __init__(self, proc=Path('/proc'), clock=time.monotonic):
        self.proc, self.clock = proc, clock
        self.lock = threading.Lock()
        self.last = self.previous = None

    def sample(self, info):
        with self.lock:
            now = self.clock()
            if self.previous and 0 <= now-self.previous[0] < 1:
                return self.last
            boot = cpu = ticks = None
            counters, rates = {}, {}
            try:
                for line in (self.proc/'stat').read_text().splitlines():
                    if line.startswith('cpu '):
                        fields=list(map(int,line.split()[1:9]))
                        if len(fields)==8:
                            ticks=sum(fields), sum(fields[3:5])
                    elif line.startswith('btime '):
                        boot=int(line.split()[1])
            except (OSError,ValueError,IndexError):
                pass
            try:
                for line in (self.proc/'net/dev').read_text().splitlines():
                    name, _, row = line.strip().partition(':')
                    if name != 'lo' and re.fullmatch('[a-zA-Z0-9._-]{1,15}', name):
                        fields=row.split()
                        counters[name]=int(fields[0]),int(fields[8])
            except (OSError,ValueError,IndexError):
                pass
            if self.previous:
                then, prev, old = self.previous
                if 0 < now-then < 90:
                    if ticks and prev:
                        cpu=used(ticks[0]-prev[0], ticks[1]-prev[1])
                    for name in counters.keys() & old.keys():
                        delta=[x-y for x,y in zip(counters[name],old[name])]
                        if min(delta)>=0:
                            rates[name]=[round(n/(now-then)) for n in delta]
            self.previous=now,ticks,counters
            self.last=dict(boot=boot,cpu=cpu,interfaces=rates,
                           memory=used(info.get('ram'),info.get('available')),
                           disk=used(info.get('total'),info.get('free')))
            return self.last
