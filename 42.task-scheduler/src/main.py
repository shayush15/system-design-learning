import time
from scheduler import TaskScheduler


def run_demo() -> None:
    print("=== Task Scheduler Simulation ===")
    sched = TaskScheduler(max_workers=2)
    sched.schedule_once(lambda: print("Ran one-shot job!"), delay_seconds=0.02)
    time.sleep(0.1)
    sched.shutdown()


if __name__ == "__main__":
    run_demo()
