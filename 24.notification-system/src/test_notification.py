import unittest
from channels import EmailChannel, NotificationChannel, RetryChannelDecorator
from enums import ChannelType, DeliveryStatus, Priority
from models import NotificationMessage
from service import NotificationService


class FlakyChannel(NotificationChannel):
    def __init__(self, fail_times: int):
        self.fail_times = fail_times
        self.attempts = 0

    def send(self, message: NotificationMessage) -> bool:
        self.attempts += 1
        return self.attempts > self.fail_times


class TestNotification(unittest.TestCase):
    def test_retry_dlq_dedupe_and_opt_out(self):
        flaky_ok = FlakyChannel(fail_times=2)
        always_bad = FlakyChannel(fail_times=99)
        svc = NotificationService(
            {
                ChannelType.EMAIL: RetryChannelDecorator(flaky_ok, max_attempts=3),
                ChannelType.SMS: RetryChannelDecorator(always_bad, max_attempts=2),
            }
        )
        m1 = NotificationMessage("u1", "a@b.com", ChannelType.EMAIL, "Hi", "Body", idempotency_key="dup1")
        self.assertEqual(svc.send(m1), DeliveryStatus.SENT)
        self.assertEqual(svc.send(m1), DeliveryStatus.DEDUPLICATED)

        m_fail = NotificationMessage("u1", "+1", ChannelType.SMS, "Fail", "Body", priority=Priority.CRITICAL)
        self.assertEqual(svc.send(m_fail), DeliveryStatus.FAILED_DLQ)
        self.assertEqual(len(svc.dlq), 1)

        svc.opt_out("u2", ChannelType.EMAIL)
        m_opt = NotificationMessage("u2", "c@d.com", ChannelType.EMAIL, "Promo", "Sale")
        self.assertEqual(svc.send(m_opt), DeliveryStatus.SKIPPED_OPT_OUT)


if __name__ == "__main__":
    unittest.main()
