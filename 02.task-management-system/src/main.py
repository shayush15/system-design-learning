from datetime import datetime, timedelta, timezone
from enums import Priority, TaskStatus
from task import ConcurrencyError
from task_manager import TaskManager


def run_simulation() -> None:
    print("=== Task Management System Simulation ===")
    manager = TaskManager()

    alice = manager.register_user("Alice", "alice@example.com")
    bob = manager.register_user("Bob", "bob@example.com")
    sprint = manager.create_task_list("Backend Sprint 14")

    parent = manager.create_task(
        list_id=sprint.list_id,
        title="Database Migration",
        description="Migrate users table to PostgreSQL with zero downtime",
        priority=Priority.HIGH,
        due_date=datetime.now(timezone.utc) + timedelta(days=3),
        assignee=alice,
        tags=["backend", "postgres"],
        actor=alice,
    )
    subtask = manager.create_task(
        list_id=sprint.list_id,
        title="Backup old DB",
        description="Snapshot primary before schema cutover",
        priority=Priority.MEDIUM,
        assignee=bob,
        actor=alice,
    )
    manager.add_subtask(parent.task_id, subtask.task_id, actor=alice)

    # Attempt illegal jump TODO -> DONE
    try:
        manager.transition_status(parent.task_id, TaskStatus.DONE, actor=alice)
    except ValueError as exc:
        print(f"Blocked invalid jump: {exc}")

    # Move parent to IN_PROGRESS and try completing with incomplete subtask
    manager.transition_status(parent.task_id, TaskStatus.IN_PROGRESS, actor=alice)
    try:
        manager.transition_status(parent.task_id, TaskStatus.DONE, actor=alice)
    except ValueError as exc:
        print(f"Blocked premature completion: {exc}")

    # Complete subtask first, then parent
    manager.transition_status(subtask.task_id, TaskStatus.IN_PROGRESS, actor=bob)
    manager.transition_status(subtask.task_id, TaskStatus.DONE, actor=bob)
    manager.transition_status(parent.task_id, TaskStatus.DONE, actor=alice)
    print(f"Parent task '{parent.title}' status: {parent.status.value} (v{parent.version})")

    # Optimistic concurrency conflict check
    try:
        manager.update_task(parent.task_id, title="Stale Edit", expected_version=1, actor=bob)
    except ConcurrencyError as exc:
        print(f"Caught OCC conflict: {exc}")

    # Comment & filter
    manager.add_comment(parent.task_id, "Verified checksums post-migration.", author=alice)
    filtered = manager.filter_tasks(sprint.list_id, status=TaskStatus.DONE, tag="postgres")
    print(f"Filtered DONE + #postgres count: {len(filtered)}")

    print("\n--- Audit Log for Parent Task ---")
    for evt in manager.get_activity_history(parent.task_id):
        print(f"  [{evt.action.value}] {evt.details}")


if __name__ == "__main__":
    run_simulation()
