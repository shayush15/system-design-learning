import unittest
from enums import PresenceStatus, ReceiptStatus
from service import ChatService


class TestChat(unittest.TestCase):
    def test_ordering_presence_delivery_and_read_receipts(self):
        svc = ChatService()
        a = svc.register_user("Alice")
        b = svc.register_user("Bob")
        conv = svc.create_conversation("DM", [a.user_id, b.user_id])

        m1 = svc.send_message(a.user_id, conv.conversation_id, "Offline msg")
        self.assertEqual(m1.status, ReceiptStatus.SENT)

        svc.set_presence(b.user_id, PresenceStatus.ONLINE)
        m2 = svc.send_message(a.user_id, conv.conversation_id, "Online msg")
        self.assertEqual(m2.status, ReceiptStatus.DELIVERED)
        self.assertEqual([m.seq for m in svc.fetch_history(conv.conversation_id, after_seq=1)], [2])

        svc.mark_read(b.user_id, conv.conversation_id, seq=2)
        self.assertEqual(m1.status, ReceiptStatus.READ)
        self.assertEqual(m2.status, ReceiptStatus.READ)


if __name__ == "__main__":
    unittest.main()
