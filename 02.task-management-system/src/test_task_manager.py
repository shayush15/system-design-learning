import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from enums import ActivityAction, Priority, TaskStatus
from task import ConcurrencyError
from task_manager import TaskManager


class TestTaskManager(unittest.TestCase):
    def setUp(self) -> None:
        self.manager = TaskManager()
        self.alice = self.manager.register_user("Alice", "alice@example.com")
        self.bob = self.manager.register_user("Bob", "bob@example.com")
        self.board = self.manager.create_task_list("Sprint")

    def test_workflow_transitions_and_reopen(self):
        t = self.manager.create_task(self.board.list_id, "API refactor", actor=self.alice)
        with self.assertRaises(ValueError):
            self.manager.transition_status(t.task_id, TaskStatus.DONE, actor=self.alice)

        self.manager.transition_status(t.task_id, TaskStatus.IN_PROGRESS, actor=self.alice)
        self.manager.transition_status(t.task_id, TaskStatus.DONE, actor=self.alice)

        with self.assertRaises(ValueError):
            self.manager.transition_status(t.task_id, TaskStatus.IN_PROGRESS, actor=self.alice)

        self.manager.transition_status(t.task_id, TaskStatus.TODO, actor=self.alice)
        self.assertEqual(t.status, TaskStatus.TODO)

    def test_recursive_subtask_completion_and_cycle_prevention(self):
        parent = self.manager.create_task(self.board.list_id, "Parent")
        child = self.manager.create_task(self.board.list_id, "Child")
        grandchild = self.manager.create_task(self.board.list_id, "Grandchild")

        self.manager.add_subtask(parent.task_id, child.task_id)
        self.manager.add_subtask(child.task_id, grandchild.task_id)

        # Cycle: grandchild -> parent must fail
        with self.assertRaises(ValueError):
            self.manager.add_subtask(grandchild.task_id, parent.task_id)

        self.manager.transition_status(parent.task_id, TaskStatus.IN_PROGRESS)
        with self.assertRaises(ValueError):
            self.manager.transition_status(parent.task_id, TaskStatus.DONE)

        self.manager.transition_status(grandchild.task_id, TaskStatus.IN_PROGRESS)
        self.manager.transition_status(grandchild.task_id, TaskStatus.DONE)
        self.manager.transition_status(child.task_id, TaskStatus.IN_PROGRESS)
        self.manager.transition_status(child.task_id, TaskStatus.DONE)
        self.manager.transition_status(parent.task_id, TaskStatus.DONE)
        self.assertEqual(parent.status, TaskStatus.DONE)

    def test_optimistic_concurrency_control(self):
        t = self.manager.create_task(self.board.list_id, "Design doc")
        v1 = t.version
        self.manager.update_task(t.task_id, title="Design doc v2", expected_version=v1)
        with self.assertRaises(ConcurrencyError):
            self.manager.update_task(t.task_id, title="Stale overwrite", expected_version=v1)

    def test_concurrent_occ_only_one_wins(self):
        t = self.manager.create_task(self.board.list_id, "Hot task")
        initial_version = t.version

        def try_edit(i: int):
            try:
                self.manager.update_task(
                    t.task_id,
                    title=f"Edit {i}",
                    expected_version=initial_version,
                )
                return "OK"
            except ConcurrencyError:
                return "CONFLICT"

        with ThreadPoolExecutor(max_workers=10) as pool:
            outcomes = list(pool.map(try_edit, range(10)))
        self.assertEqual(outcomes.count("OK"), 1)
        self.assertEqual(outcomes.count("CONFLICT"), 9)

    def test_filters_and_activity_audit_log(self):
        soon = datetime.now(timezone.utc) + timedelta(days=1)
        t1 = self.manager.create_task(
            self.board.list_id,
            "Fix React hydration bug",
            priority=Priority.URGENT,
            assignee=self.alice,
            due_date=soon,
            tags=["frontend", "bug"],
            actor=self.alice,
        )
        self.manager.add_comment(t1.task_id, "Reproduced on Safari", self.bob)
        self.manager.add_tag(t1.task_id, "p0", actor=self.alice)

        matches = self.manager.filter_tasks(
            self.board.list_id,
            priority=Priority.URGENT,
            assignee=self.alice,
            tag="p0",
            query="hydration",
        )
        self.assertEqual(len(matches), 1)
        actions = [e.action for e in self.manager.get_activity_history(t1.task_id)]
        self.assertIn(ActivityAction.CREATED, actions)
        self.assertIn(ActivityAction.COMMENT_ADDED, actions)
        self.assertIn(ActivityAction.TAG_ADDED, actions)


if __name__ == "__main__":
    unittest.main()
