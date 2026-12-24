from vcs import Repository


def run_demo() -> None:
    print("=== Mini Git Simulation ===")
    repo = Repository()
    repo.add("app.py", "print('v1')")
    c1 = repo.commit("Initial commit")
    repo.create_branch("feature")
    repo.checkout("feature")
    repo.add("app.py", "print('v2')")
    c2 = repo.commit("Feature v2")
    print("Feature log:", [(c.commit_id, c.message) for c in repo.log()])
    repo.checkout("main")
    print("Main app.py:", repo.read_file("app.py"), "| head:", c1.commit_id, "!=", c2.commit_id)


if __name__ == "__main__":
    run_demo()
