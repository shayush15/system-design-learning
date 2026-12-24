import unittest
from models import Lesson
from service import LMSService


class TestLMS(unittest.TestCase):
    def test_enrollment_progress_and_certificate_idempotency(self):
        svc = LMSService()
        l1 = Lesson("L1", 10)
        l2 = Lesson("L2", 15)
        c = svc.create_course("LLD", "i1", [l1, l2])
        with self.assertRaises(PermissionError):
            svc.complete_lesson("s1", c.course_id, l1.lesson_id)

        svc.enroll("s1", c.course_id)
        pct1, cert1 = svc.complete_lesson("s1", c.course_id, l1.lesson_id)
        self.assertEqual(pct1, 50.0)
        self.assertIsNone(cert1)

        pct2, cert2 = svc.complete_lesson("s1", c.course_id, l2.lesson_id)
        self.assertEqual(pct2, 100.0)
        self.assertIsNotNone(cert2)

        # Idempotent re-completion returns same certificate
        _, cert3 = svc.complete_lesson("s1", c.course_id, l2.lesson_id)
        self.assertEqual(cert2, cert3)


if __name__ == "__main__":
    unittest.main()
