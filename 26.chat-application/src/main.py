from enums import PresenceStatus
from service import ChatService


def run_demo() -> None:
    print("=== Chat Application Simulation ===")
    svc = ChatService()
    alice = svc.register_user("Alice")
    bob = svc.register_user("Bob")
    svc.set_presence(bob.user_id, PresenceStatus.ONLINE)

    conv = svc.create_conversation("DM", [alice.user_id, bob.user_id])
    m1 = svc.send_message(alice.user_id, conv.conversation_id, "Hey Bob!")
    print(f"Sent seq={m1.seq} | status={m1.status.value}")
    svc.mark_read(bob.user_id, conv.conversation_id, m1.seq)
    print(f"After Bob reads -> status={m1.status.value}")


if __name__ == "__main__":
    run_demo()
