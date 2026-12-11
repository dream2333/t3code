# Qoder ACP v2 recording for T3 Code #52789

This records a real Qoder turn from the public `qoder-agent-acp` adapter at `f68f513`, with a signed-in local Qoder CLI. In a disposable workspace, an Explore subagent read a `package.json` whose name was `qoder-card-smoke`. The recording retains the four real `session_message` frames, the child announcement and idle states, the Read call, and the parent answer in their recorded order. The workspace path is replaced at replay time. The turn's prompt envelope was reduced to its task, and account, reasoning, configuration, and unrelated tool metadata were omitted.

The live provider did not emit `session_message_chunk`. With `QODER_REPLAY_CONTROLS=1`, the launcher adds a synthetic chunk for the recorded child reply and an unrelated `future_test_update` before the parent's idle state. Both controls are absent by default and are separate from the recording. With `QODER_REPLAY_PARENT_ONLY=1`, the launcher replays the recording with only the child-side reply removed. Its linked parent-side copy and all other recorded frames remain in their original order.

With `QODER_REPLAY_REPLY_PATCHES=1`, the launcher sends synthetic controls after the recorded reply. It sends assistant snapshots and directed updates that share an ID, alongside distinct messages with identical text. Replacement and both clear forms must update the matching reply without changing independent messages. The controls also send a metadata-only patch after a newer snapshot and replace a text reply with an image. Two additional runs inject a parent copy with a different suffix past the display limit or an image copy that predates a newer assistant snapshot. Equal complete copies are verified in the regular patch run. The verifier checks every persisted assistant row in the child conversation and the parent work log.

## Replay through T3 Code

Use Python 3.9 or newer. With dependencies installed in the [PR source checkout](https://github.com/pingdotgg/t3code/pull/52789) and T3 Code nightly `0.1.16-nightly.20261210.6017` available as `t3`, run the following from this directory. The verifier starts seven isolated loopback servers on ports 3883–3889 and checks their persisted SQLite projections. It uses no Qoder credentials or live provider. It leaves the temporary databases in the directory printed at startup.

```sh
python3 verify.py "$PWD" /path/to/t3code-pr-checkout
```

The run on `59e26a08` yielded the following results.

| Build and fixture | Persisted parent work-log warnings | Child |
| --- | --- | --- |
| Released nightly, with controls | `session_message`, `session_message_chunk`, `future_test_update` | One completed child and one Read |
| PR head, with controls | `session_message_chunk`, `future_test_update` | One completed child and one Read |
| PR head, recorded traffic only | None | One completed child and one Read |
| PR head, parent-only reply control | `session_message` | One completed child and one Read |
| PR head, reply patch controls | None | One completed child, one Read, and eight assistant rows with the expected replacements, clears, latest snapshot, and bounded long reply |
| PR head, different long-text suffix | `session_message` | Same child transcript as the patch run |
| PR head, stale parent image | `session_message` | Same child transcript as the patch run |

To inspect a run manually, register the absolute path to this directory's `qoder-agent-acp` as a local ACP Registry command and send one prompt on the default model. The launcher replays the same turn on each new connection.
