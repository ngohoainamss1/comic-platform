"""
Automated integration test for dual-tab / multi-agent communication via AgentMessageBus.
"""

from pathlib import Path
import sys

root_dir = Path(__file__).resolve().parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from core.agent_bus import AgentMessageBus


def test_agent_bus_messaging_and_state():
    db_path = root_dir / "data" / "test_agent_bus.db"
    if db_path.exists():
        db_path.unlink()

    bus = AgentMessageBus(db_path=db_path)

    # 1. Test Tab 1 (architect) sending message to Tab 2 (developer)
    msg_id = bus.send_message(sender="architect", recipient="developer", content="Design spec ready: Implement feature X.")
    assert msg_id > 0

    # 2. Test Tab 2 (developer) getting messages
    messages = bus.get_messages("developer")
    assert len(messages) == 1
    assert messages[0]["sender"] == "architect"
    assert "Design spec ready" in messages[0]["content"]

    # 3. Test Broadcast message to all
    bus.send_message(sender="architect", recipient="all", content="Global broadcast: Sprint 1 started.")
    
    dev_messages = bus.get_messages("developer")
    assert len(dev_messages) == 1
    assert "Global broadcast" in dev_messages[0]["content"]

    # 4. Test Shared State synchronization across tabs
    bus.set_state("active_task", {"task_id": "T-101", "status": "in_progress"})
    state = bus.get_state("active_task")
    assert state is not None
    assert state["task_id"] == "T-101"
    assert state["status"] == "in_progress"

    # Cleanup test db
    if db_path.exists():
        db_path.unlink()
    print("Dual-tab communication test passed successfully!")
