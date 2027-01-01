"""Fixed maintenance intents: never accept a command, device path or journal text."""
import json
import os
from pathlib import Path
import re
import subprocess
import threading
import time

from .policy import Error
from .reader import Reader

UNITS = ('nostalgiabox','nbxweb','nbx-maint','nbx-net-admin')
DISK = re.compile(r'(?:sd[a-z]+|nvme[0-9]+n[0-9]+|mmcblk[0-9]+|vd[a-z]+)')
SYSTEMCTL = '/usr/bin/systemctl'
ENV = {'LC_ALL':'C','PATH':'/usr/sbin:/usr/bin:/sbin:/bin'}


def _call(args, *, check=True):
    result = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, cwd='/', env=ENV, timeout=1.8)
    if (check and result.returncode) or len(result.stdout)>262144:
        raise ValueError()
    return result.stdout.decode('utf-8','replace')


def journal(unit, severity):
    if unit not in UNITS or type(severity) is not int or severity not in (3,4,6):
        raise ValueError()
    output = _call(['/usr/bin/journalctl','--no-pager','--quiet','-r','-n','100',
                    '-p',str(severity),'-u',unit+'.service','-o','json',
                    '--output-fields=_SYSTEMD_UNIT,PRIORITY,MESSAGE'])
    events=[]
    for line in output.splitlines():
        row=json.loads(line)
        if row.get('_SYSTEMD_UNIT')!=unit+'.service':
            continue
        priority=int(row['PRIORITY'])
        if 0<=priority<=severity:
            event=dict(unit=unit,priority=priority,time=int(row['__REALTIME_TIMESTAMP'])//1000000)
            message=row.get('MESSAGE')
            if isinstance(message,str):
                for word, label in (('permission denied','permission'),('timed out','timeout'),
                                    ('no space left','full'),('no such file','missing'),
                                    ('traceback','exception'),('connection refused','connection')):
                    if word in message.lower():
                        event['kind']=label
                        break
            events.append(event)
    return events


def smart(name):
    if not isinstance(name,str) or not DISK.fullmatch(name):
        raise ValueError()
    # Sleeping devices stay asleep. Health alarms are nonzero exit statuses too.
    try:
        raw=_call(['/usr/sbin/smartctl','-n','standby','-j','-H','-A','/dev/'+name],check=False)
        data=json.loads(raw)
    except FileNotFoundError:
        return dict(passed=None,temperature=None,reason='missing')
    except (OSError,ValueError,subprocess.TimeoutExpired):
        return dict(passed=None,temperature=None,reason='unavailable')
    passed=data.get('smart_status',{}).get('passed')
    temp=data.get('temperature',{}).get('current')
    result=dict(passed=passed if type(passed) is bool else None,
                temperature=temp if type(temp) is int and -40 <= temp <= 150 else None)
    if result['passed'] is None:
        result['reason']='unavailable'
    return result


def devices():
    result=[]
    for p in sorted(Path('/sys/block').glob('*')):
        if DISK.fullmatch(p.name):
            try:
                size=int((p/'size').read_text())*512
            except (OSError,ValueError):
                continue
            result.append(dict(name=p.name,size=size))
    return result[:32]


def overview():
    lines=_call([SYSTEMCTL,'--no-pager','show','--property=Id,ActiveState,NRestarts',
                 *(u+'.service' for u in UNITS)], check=False)
    services={}
    for section in lines.strip().split('\n\n'):
        data=dict(line.split('=',1) for line in section.splitlines() if '=' in line)
        unit=data.get('Id','').removesuffix('.service')
        status=data.get('ActiveState')
        if unit in UNITS and status in ('active','failed','inactive','activating','deactivating','reloading'):
            services[unit]=dict(state=status,restarts=int(data.get('NRestarts',0)))
    return dict(disks=devices(),services=services,restart=os.environ.get('NBX_SERVICE_RESTART')=='1')


def _restart(api, unit):
    try:
        # Allow the web gateway to deliver the 202 before restarting itself.
        time.sleep(1)
        with Reader(api.player[0]).hold(api.cfg['media_root'],extra=False) as reader:
            if unit=='nostalgiabox':
                reader._rpc({'standby_once':True})
            _call([SYSTEMCTL,'--no-pager','--no-ask-password','--job-mode=fail',
                   '--no-block','try-restart',unit+'.service'])
    except (OSError,Error,ValueError,subprocess.TimeoutExpired):
        import logging
        logging.warning('Studio: service restart refused or unavailable: %s',unit)
    finally:
        with api.lock:
            api.busy=False


def dispatch(api, body):
    op=body.get('op')
    unit=body.get('unit')
    try:
        if body=={'action':'care','op':'overview'}:
            return 200,overview()
        if op=='journal' and set(body)=={'action','op','unit','severity'}:
            if unit not in UNITS or type(body['severity']) is not int or body['severity'] not in (3,4,6):
                return 400,{}
            return 200,dict(events=journal(unit,body['severity']))
        if op=='smart' and set(body)=={'action','op','disk'}:
            if body['disk'] not in [p['name'] for p in devices()]:
                return 400,{}
            return 200,smart(body['disk'])
        if (op=='restart' and set(body)=={'action','op','unit','confirm'}
                and unit in UNITS and body['confirm'] is True):
            if unit == 'nbx-net-admin' or os.environ.get('NBX_SERVICE_RESTART')!='1':
                return 403,{}
            with api.lock:
                if api.busy or api.pending:
                    return 409,{}
                api.busy=True
                try:
                    threading.Thread(target=_restart,args=(api,unit),daemon=True).start()
                except RuntimeError:
                    api.busy=False
                    return 503,{}
            return 202,{}
    except (OSError,ValueError,TypeError,KeyError,AttributeError,subprocess.TimeoutExpired):
        return 503,{}
    return 400,{}
