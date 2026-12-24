import unittest
from service import LinkedInService


class TestLinkedIn(unittest.TestCase):
    def test_connections_2nd_degree_and_idempotent_job_apply(self):
        svc = LinkedInService()
        a = svc.register_member("A", "Eng")
        b = svc.register_member("B", "Eng")
        c = svc.register_member("C", "Eng")

        r1 = svc.send_connection(a.member_id, b.member_id)
        svc.respond_connection(r1.request_id, True)
        r2 = svc.send_connection(b.member_id, c.member_id)
        svc.respond_connection(r2.request_id, True)

        self.assertEqual([m.member_id for m in svc.suggest_2nd_degree(a.member_id)], [c.member_id])

        job = svc.post_job(c.member_id, "Senior Python", "Acme")
        self.assertTrue(svc.apply_job(a.member_id, job.job_id))
        self.assertFalse(svc.apply_job(a.member_id, job.job_id))


if __name__ == "__main__":
    unittest.main()
