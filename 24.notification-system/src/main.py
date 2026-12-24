from channels import EmailChannel, PushChannel, RetryChannelDecorator, SMSChannel
from enums import ChannelType, Priority
from models import NotificationMessage
from service import NotificationService


def run_demo() -> None:
    print("=== Notification System Simulation ===")
    email = EmailChannel()
    svc = NotificationService(
        {
            ChannelType.EMAIL: RetryChannelDecorator(email, max_attempts=3),
            ChannelType.SMS: RetryChannelDecorator(SMSChannel(), max_attempts=3),
            ChannelType.PUSH: PushChannel(),
        }
    )
    msg = NotificationMessage("u1", "u1@example.com", ChannelType.EMAIL, "Welcome", "Hello!", idempotency_key="k1")
    print("First send:", svc.send(msg).value)
    print("Duplicate retry:", svc.send(msg).value)
    svc.opt_out("u1", ChannelType.SMS)
    otp = NotificationMessage("u1", "+1555", ChannelType.SMS, "OTP", "123456", priority=Priority.CRITICAL)
    print("Critical OTP despite opt-out:", svc.send(otp).value)


if __name__ == "__main__":
    run_demo()
