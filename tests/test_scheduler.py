import threading
import unittest
from datetime import datetime, timedelta

from scheduler import Scheduler


class SchedulerTests(unittest.TestCase):
    def test_runs_due_callbacks_with_equal_run_times(self):
        scheduler = Scheduler()
        completed = set()
        callbacks_finished = threading.Event()
        run_at = datetime.now() - timedelta(seconds=1)

        def record(value):
            completed.add(value)
            if len(completed) == 2:
                callbacks_finished.set()

        scheduler.schedule(run_at, record, "first")
        scheduler.schedule(run_at, record, "second")

        self.assertEqual(scheduler.pending_count, 2)

        runner = threading.Thread(target=scheduler.run)
        runner.start()
        try:
            self.assertTrue(callbacks_finished.wait(timeout=2))
            self.assertEqual(completed, {"first", "second"})
        finally:
            scheduler.stop()
            runner.join(timeout=2)

        self.assertFalse(runner.is_alive())

    def test_stop_wakes_scheduler_waiting_for_work(self):
        scheduler = Scheduler()
        runner = threading.Thread(target=scheduler.run)
        runner.start()

        scheduler.stop()
        runner.join(timeout=1)

        self.assertFalse(runner.is_alive())


if __name__ == "__main__":
    unittest.main()
