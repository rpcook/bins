import heapq
import itertools
import logging
import threading
from datetime import datetime


logger = logging.getLogger(__name__)


class Scheduler:
    def __init__(self):
        self._events = []
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._sequence = itertools.count()

    @property
    def pending_count(self):
        with self._lock:
            return len(self._events)

    def schedule(self, when, func, *args, **kwargs):
        logger.debug("Scheduler adding job.")
        with self._lock:
            heapq.heappush(
                self._events,
                (when, next(self._sequence), func, args, kwargs),
            )

    def stop(self):
        logger.debug("Scheduler stopping.")
        self._stop_event.set()

    def run(self):
        while not self._stop_event.is_set():
            job = None
            with self._lock:
                if self._events and self._events[0][0] <= datetime.now():
                    job = heapq.heappop(self._events)

            if job:
                _, _, func, args, kwargs = job
                logger.debug("Scheduler launching job.")
                threading.Thread(
                    target=func, args=args, kwargs=kwargs, daemon=True
                ).start()
            else:
                self._stop_event.wait(0.5)
