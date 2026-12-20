from datetime import datetime, timezone
from threading import Lock
from typing import Callable, Dict, List

from apscheduler.executors.pool import ThreadPoolExecutor
from apscheduler.schedulers.blocking import BlockingScheduler

from pyccx.app.context import Context
from pyccx.app.job import Job


class JobQueue:
    def __init__(self, context: Context):
        self.__context: Context = context
        self.__scheduler: BlockingScheduler = None
        self._stop_lock = Lock()

    @property
    def context(self) -> Context:
        return self.__context

    @property
    def scheduler(self) -> BlockingScheduler:
        if self.__scheduler is None:
            executors = {"default": ThreadPoolExecutor(max_workers=8)}
            self.__scheduler = BlockingScheduler(executors=executors, timezone=timezone.utc)
        return self.__scheduler

    def start(self):
        if not self.scheduler.running:
            self.scheduler.start()

    def stop(self, wait=True):
        with self._stop_lock:
            if self.__scheduler is not None and self.__scheduler.running:
                # APScheduler 3.10 may clear the job store while a one-shot
                # dispatch is still removing its completed job. Pause and
                # wait for the current job-store pass before shutdown.
                self.__scheduler.pause()
                with self.__scheduler._jobstores_lock:
                    pass
                self.__scheduler.shutdown(wait=wait)

    def _cast_args(self, args: List) -> List:
        if args is None:
            return []
        else:
            return list(args)

    def _cast_kwargs(self, kwargs):
        return kwargs if kwargs is not None else {}

    def _cast_when(self, interval: int, when: str) -> datetime:
        if "any" == when:
            return None
        elif "open" == when:
            next_timestamp = datetime.now().timestamp() // interval * interval + interval
            return datetime.fromtimestamp(next_timestamp, timezone.utc)

        raise ValueError("when must be any or open")

    def run_once(self, callback: Callable, args: List = None, kwargs: Dict = None) -> Job:
        args = self._cast_args(args)
        kwargs = self._cast_kwargs(kwargs)

        job = Job(callback=callback)
        job.aps_job = self.scheduler.add_job(
            func=job.run,
            name=job.name,
            args=(self.__context, args, kwargs),
        )

        return job

    def run_repeating(
        self,
        callback: Callable,
        interval: int,
        args: List = None,
        kwargs: Dict = None,
        when: str = "any",
        misfire_grace_time: int = None,
    ) -> Job:
        args = self._cast_args(args)
        kwargs = self._cast_kwargs(kwargs)
        start_date = self._cast_when(interval=interval, when=when)

        job = Job(callback=callback)
        job.aps_job = self.scheduler.add_job(
            func=job.run,
            name=job.name,
            seconds=interval,
            trigger="interval",
            start_date=start_date,
            args=(self.__context, args, kwargs),
            misfire_grace_time=misfire_grace_time,
        )

        return job
