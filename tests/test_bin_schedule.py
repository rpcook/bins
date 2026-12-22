import sys
import types
import unittest
from datetime import date, datetime, timedelta
from unittest.mock import ANY, Mock, mock_open, patch


mock_gpio_module = types.ModuleType("MockGPIO")
mock_gpio_module.MockGPIO = lambda: None
with patch.dict(sys.modules, {"MockGPIO": mock_gpio_module, "RPi.GPIO": None}):
    import main


class BinScheduleRefreshTests(unittest.TestCase):
    def test_replaces_schedule_only_after_complete_refresh(self):
        retrieval = Mock(
            retrieve=Mock(
                return_value={
                    "Brown caddy": date(2026, 12, 31),
                    "purple": date(2026, 12, 31),
                    "black": date(2027, 1, 7),
                    "blue": date(2027, 1, 13),
                    "brown": date(2027, 1, 15),
                }
            )
        )
        schedule = main.binSchedule(retrieval)

        schedule.refresh_collection_dates("example address")

        self.assertEqual(
            schedule.getBinDates(),
            {
                "purple": date(2026, 12, 31),
                "black": date(2027, 1, 7),
                "blue": date(2027, 1, 13),
                "brown": date(2027, 1, 15),
            },
        )
        retrieval.retrieve.assert_called_once_with("example address")

    def test_failed_or_partial_refresh_keeps_last_successful_schedule(self):
        previous_dates = {"purple": date(2026, 12, 31)}
        retrieval = Mock(
            retrieve=Mock(
                return_value={
                    "Brown caddy": date(2027, 1, 13),
                    "purple": date(2027, 1, 13),
                    "black": date(2027, 1, 14),
                    "blue": date(2027, 1, 15),
                }
            )
        )
        schedule = main.binSchedule(retrieval)
        schedule.date_information_int = previous_dates

        with self.assertRaises(main.CollectionRetrievalError):
            schedule.refresh_collection_dates("example address")

        self.assertIs(schedule.date_information_int, previous_dates)

    def test_failed_refresh_keeps_schedule_and_uses_existing_retry_feedback(self):
        previous_dates = {"purple": date(2026, 12, 31)}
        retrieval = Mock(
            retrieve=Mock(
                side_effect=main.CollectionRetrievalError("council unavailable")
            )
        )
        schedule = main.binSchedule(retrieval)
        schedule.date_information_int = previous_dates
        scheduler = Mock()
        status_led = Mock()

        with patch("builtins.open", mock_open(read_data="example address\n")):
            with patch.object(main, "datetime") as mocked_datetime:
                mocked_datetime.now.return_value = datetime(2026, 12, 18, 12, 0)
                with patch.object(main, "next_schedule_time") as next_schedule_time:
                    with patch.object(main, "LEDpatterns"):
                        with self.assertLogs("main", level="ERROR"):
                            schedule.web_scrape(scheduler, status_led)

        self.assertIs(schedule.date_information_int, previous_dates)
        status_led.push_job.assert_any_call("error", 40, ANY)
        status_led.remove_job.assert_called_once_with("web_scrape")
        scheduler.schedule.assert_called_once()
        retry_time, callback, *callback_args = scheduler.schedule.call_args.args
        self.assertEqual(callback, schedule.web_scrape)
        self.assertEqual(callback_args, [scheduler, status_led])
        self.assertEqual(retry_time, datetime(2026, 12, 18, 12, 30))
        next_schedule_time.assert_not_called()

        retrieval.retrieve.side_effect = main.CollectionRetrievalError("network error")
        with self.assertRaises(main.CollectionRetrievalError):
            schedule.refresh_collection_dates("example address")

        self.assertIs(schedule.date_information_int, previous_dates)


if __name__ == "__main__":
    unittest.main()
