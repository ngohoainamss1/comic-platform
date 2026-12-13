# Context Persistence Rule

All subagents, swarm workers, and coordinators operating within this workspace must adhere to the following context persistence protocol:

1. **State Checkpointing**: Whenever a major task or file audit is completed, save your state using `scripts/report/context_manager.py`.
2. **Fork / Resume**: When restarting or spawning helper agents, load previous checkpoints from `brain/context_checkpoint.json` to instantly restore context.
3. **Board Logging**: Post critical milestones to the swarm message board so no context is ever lost across turns.
