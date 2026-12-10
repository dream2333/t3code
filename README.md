# Qoder ACP v2 recording for T3 Code #52789

This records a real Qoder turn from the public `qoder-agent-acp` adapter at `f68f513`, with a signed-in local Qoder CLI. In a disposable workspace, an Explore subagent read a `package.json` whose name was `qoder-card-smoke`. The recording retains the four real `session_message` frames, the child announcement and idle states, the Read call, and the parent answer in their recorded order. The workspace path is replaced at replay time. The turn's prompt envelope was reduced to its task, and account, reasoning, configuration, and unrelated tool metadata were omitted.

The live provider did not emit `session_message_chunk`. With `QODER_REPLAY_CONTROLS=1`, the launcher adds a synthetic chunk for the recorded child reply and an unrelated `future_test_update` before the parent's idle state. Both controls are absent by default and are separate from the recording. With `QODER_REPLAY_PARENT_ONLY=1`, the launcher replays the recording with only the child-side reply removed. Its linked parent-side copy and all other recorded frames remain in their original order.

With `QODER_REPLAY_REPLY_PATCHES=1`, the launcher adds synthetic message updates after the recorded reply. It adds a second linked reply, replaces the first with the same text as the second, and replaces the second with a content-only patch. It adds a third reply with identical text before clearing the second. The verifier checks all three final reply rows in the child conversation and confirms that the third reply still matches its parent-side copy.

## Replay through T3 Code

Use Python 3.9 or newer. With dependencies installed in the [PR source checkout](https://github.com/pingdotgg/t3code/pull/52789) and T3 Code nightly `0.1.16-nightly.20261210.6017` available as `t3`, run the following from this directory. The verifier starts five isolated loopback servers on ports 3883–3887 and checks their persisted SQLite projections. It uses no Qoder credentials or live provider. It leaves the temporary databases in the directory printed at startup.

```sh
python3 verify.py "$PWD" /path/to/t3code-pr-checkout
```

The run on `903616c3` yielded the following results.

| Build and fixture | Persisted parent work-log warnings | Child |
| --- | --- | --- |
| Released nightly, with controls | `session_message`, `session_message_chunk`, `future_test_update` | One completed child and one Read |
| PR head, with controls | `session_message_chunk`, `future_test_update` | One completed child and one Read |
| PR head, recorded traffic only | None | One completed child and one Read |
| PR head, parent-only reply control | `session_message` | One completed child and one Read |
| PR head, reply patch controls | None | One completed child, one Read, and three independent reply rows with the expected replacement and clear |

To inspect a run manually, register the absolute path to this directory's `qoder-agent-acp` as a local ACP Registry command and send one prompt on the default model. The launcher replays the same turn on each new connection.
