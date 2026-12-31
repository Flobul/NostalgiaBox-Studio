"""Optional outgoing Sinric Pro TV bridge. No inbound port or microphone."""
from __future__ import annotations

import asyncio
import os
import queue
import threading
import time
from concurrent.futures import Future


class Voice:
    def __init__(self, local):
        self.local = local
        self.commands = queue.Queue(maxsize=8)
        self.worker = None
        self.connection = 'disabled'
        self.generation = 0
        self.stop_event = threading.Event()
        self.keys = tuple(os.environ.get('SINRICPRO_'+key, '').strip()
                          for key in ('APP_KEY','APP_SECRET','DEVICE_ID'))

    def status(self):
        return self.connection if self.local.features['google_home'] else 'disabled'

    def sync(self):
        if not self.local.features['google_home']:
            self.close()
        elif not all(self.keys):
            self.stop_event.clear()
            self.connection='unconfigured'
        elif self.worker is None or not self.worker.is_alive():
            self.connection='connecting'
            self.stop_event=threading.Event()
            self.worker=threading.Thread(target=self._run,daemon=True,name='voice')
            self.worker.start()

    def _run(self):
        try:
            asyncio.run(self._serve())
        except ImportError:
            self.connection='missing_sdk'
        except Exception:
            self.connection='error'

    def _attach(self, tv):
        def handler(action):
            async def submit(value):
                if self.stop_event.is_set():
                    return False
                if action=='channel':
                    raw=str(value.get('number','') if isinstance(value,dict) else '')
                    if not raw.isascii() or not raw.isdigit() or len(raw)>3:
                        return False
                    value=int(raw)
                answer=Future()
                try:
                    self.commands.put_nowait((self.generation,time.monotonic()+1,action,value,answer))
                    return await asyncio.wait_for(asyncio.wrap_future(answer),1.25)
                except (queue.Full,asyncio.TimeoutError):
                    return False
            return submit
        tv.on_power_state(handler('power'))
        tv.on_volume(handler('volume'))
        tv.on_adjust_volume(handler('adjust'))
        tv.on_mute(handler('mute'))
        tv.on_change_channel(handler('channel'))
        tv.on_skip_channels(handler('skip'))

    async def _serve(self):
        from sinricpro import (SinricPro, SinricProTV, SinricProConfig,
                               SinricProLogger, LogLevel)
        SinricProLogger.set_level(LogLevel.NONE)
        client=SinricPro.get_instance()
        key,secret,device=self.keys
        tv=client.get(device)
        if tv is None:
            tv=SinricProTV(device)
            client.add(tv)
        self._attach(tv)
        config=SinricProConfig(app_key=key,app_secret=secret,local_control=False,mdns=False)
        try:
            if self.stop_event.is_set():
                return
            task=asyncio.create_task(client.begin(config))
            while not self.stop_event.is_set():
                if task.done():
                    task.result()
                    self.connection='online' if client.is_connected() else 'connecting'
                await asyncio.sleep(.2)
        finally:
            if 'task' in locals() and not task.done():
                task.cancel()
                await asyncio.gather(task,return_exceptions=True)
            await client.stop()

    def tick(self):
        if self.stop_event.is_set() and self.local.features['google_home'] and self.worker and not self.worker.is_alive():
            self.sync()
        try:
            generation,until,action,value,answer=self.commands.get_nowait()
        except queue.Empty:
            return
        if answer.set_running_or_notify_cancel():
            try:
                ok=generation==self.generation and time.monotonic()<until and self.execute(action,value)
            except Exception:
                ok=False
            answer.set_result(ok)

    def execute(self, action, value):
        if not self.local.features['google_home']:
            return False
        app=self.local.app
        if action=='power' and type(value) is bool:
            if app.standby == value:
                app._toggle_standby()
            return True
        if app.standby:
            return False
        if action=='mute' and type(value) is bool:
            if app.muted != value:
                app._toggle_mute()
            return True
        if type(value) is not int:
            return False
        if action=='adjust' and -100<=value<=100:
            action,value='volume',min(100,max(0,app.volume+value))
        if action=='skip' and 0<abs(value)<=32:
            channels=list(app.lineup.numbers)
            value=channels[(channels.index(app.lineup.current.number)+value)%len(channels)]
            action='channel'
        return action in ('volume','channel') and self.local._command({'action':action,'value':value})==200

    def close(self):
        self.generation+=1
        self.stop_event.set()
        self.connection='disabled'