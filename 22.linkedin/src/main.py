from service import LinkedInService


def run_demo() -> None:
    print("=== LinkedIn Simulation ===")
    svc = LinkedInService()
    alice = svc.register_member("Alice", "Staff Engineer")
    bob = svc.register_member("Bob", "Backend Dev")
    carol = svc.register_member("Carol", "React Lead")

    r1 = svc.send_connection(alice.member_id, bob.member_id)
    svc.respond_connection(r1.request_id, True)
    r2 = svc.send_connection(bob.member_id, carol.member_id)
    svc.respond_connection(r2.request_id, True)

    suggestions = svc.suggest_2nd_degree(alice.member_id)
    print("Alice 2nd-degree suggestions:", [m.name for m in suggestions])


if __name__ == "__main__":
    run_demo()
