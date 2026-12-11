from concurrent.futures import ThreadPoolExecutor
import json, os, pathlib, sqlite3, subprocess, sys, tempfile, time, urllib.request
kit = pathlib.Path(sys.argv[1])
checkout = pathlib.Path(sys.argv[2])
work = pathlib.Path(tempfile.mkdtemp(prefix="qoder-acp-publish-proof."))
ws = work / "workspace"
ws.mkdir()
(ws / "package.json").write_text('{"name":"qoder-card-smoke"}\n')
prompt = "Ask one Explore subagent to read package.json and report the package name."
def verify(mode, port, command, controls, parent_only, expected, reply_patches=False, mismatch=""):
    base = work / mode
    userdata = base / "userdata"
    userdata.mkdir(parents=True)
    provider = 'acpRegistry_qoder_warning_test'
    (userdata / "settings.json").write_text(json.dumps({"providerInstances": {provider: {
        "driver": "acpRegistry", "displayName": "Qoder ACP recording", "enabled": True,
        "config": {"source": "local", "commandPath": str(kit / "qoder-agent-acp")}
    }}}))
    env = {
        **os.environ,
        "QODER_REPLAY_CONTROLS": str(int(controls)),
        "QODER_REPLAY_PARENT_ONLY": str(int(parent_only)),
        "QODER_REPLAY_REPLY_PATCHES": str(int(reply_patches)),
        "QODER_REPLAY_MISMATCH": mismatch,
    }
    with (base / "server.log").open("wb") as log:
        proc = subprocess.Popen([*command, 'serve', '--mode','web','--host','127.0.0.1','--port',str(port),'--base-dir',str(base),str(ws)],stdout=log,stderr=log,env=env)
        try:
            for _ in range(100):
                if proc.poll() is not None:
                    raise RuntimeError(f"{mode} server exited; see {base/'server.log'}")
                try:
                    urllib.request.urlopen(f"http://127.0.0.1:{port}/.well-known/t3/environment",timeout=1).close()
                    break
                except OSError:
                    time.sleep(.15)
            else:
                raise RuntimeError(f"{mode} not ready")
            subprocess.run([*command,'project','add','--base-dir',str(base),str(ws)],check=True,capture_output=True,timeout=20)
            complete=subprocess.run([*command,'thread','start','--base-dir',str(base),'--provider',provider,'--model','default','--title',mode,'--wait','--json',str(ws),prompt],check=True,capture_output=True,text=True,timeout=30)
            run=json.loads(complete.stdout.splitlines()[-1])
            assert run['status']=='completed' and 'qoder-card-smoke' in run['reply'],run
            db=sqlite3.connect(f"file:{userdata/'statev2.sqlite'}?mode=ro",uri=True)
            [(parent,child,status)] = db.execute("select thread_id, child_thread_id, status from orchestration_v2_projection_subagents")
            assert status=="completed"
            [(reads,)]=db.execute("select count(*) from orchestration_v2_projection_turn_items where thread_id=? and json_extract(payload_json,'$.title') like 'Read %/package.json'",(child,))
            assert reads == 1
            warnings={title.removeprefix('Unsupported ACP update: ') for title, in db.execute("select json_extract(payload_json,'$.title') as title from orchestration_v2_projection_turn_items where thread_id=? and title like 'Unsupported ACP update: %'",(parent,))}
            assert warnings==expected,(mode,warnings,expected)
            if reply_patches:
                replies = db.execute("""
                    select json_extract(items.payload_json, '$.nativeItemRef.nativeId'),
                           json_extract(messages.payload_json, '$.text')
                    from orchestration_v2_projection_turn_items items
                    join orchestration_v2_projection_messages messages
                    on messages.message_id = json_extract(items.payload_json, '$.messageId')
                    where items.thread_id = ?
                      and json_extract(items.payload_json, '$.type') = 'assistant_message'
                """, (child,))
                rows = {native_id.split(":message:", 1)[1]: text for native_id, text in replies}
                assert len(rows) == 8, (mode, rows)
                assert rows.pop("reply-control-child") == "", (mode, rows)
                assert rows.pop("reply-control-clear-array") == "", (mode, rows)
                assert rows.pop("reply-control-unchanged") == "Synthetic replacement", (mode, rows)
                assert rows.pop("unrelated-assistant") == "Synthetic second reply", (mode, rows)
                assert rows.pop("reply-control-snapshot") == "Newest snapshot", (mode, rows)
                assert rows.pop("reply-control-image") == "[ACP image (image/png)]", (mode, rows)
                assert rows.pop("reply-control-long") == "x" * 65536, (mode, rows)
                assert list(rows.values()) == ["Synthetic second reply"], (mode, rows)
            return mode,sorted(warnings),status,reads
        finally:
            proc.terminate()
            proc.wait(timeout=15)
print('Evidence workspace:',work,flush=True)
nightly = ['t3']
patched = ['node', str(checkout / 'apps/server/src/bin.ts')]
args = [
    ('nightly-with-controls', 3883, nightly, True, False,
     {'session_message', 'session_message_chunk', 'future_test_update'}),
    ('pr-head-with-controls', 3884, patched, True, False,
     {'future_test_update', 'session_message_chunk'}),
    ('pr-head-recorded-only', 3885, patched, False, False, set()),
    ('pr-head-parent-only', 3886, patched, False, True, {'session_message'}),
    ('pr-head-reply-patches', 3887, patched, False, False, set(), True),
    ('pr-head-different-long-text', 3888, patched, False, False, {'session_message'}, True, "text"),
    ('pr-head-stale-image', 3889, patched, False, False, {'session_message'}, True, "image"),
]
with ThreadPoolExecutor(max_workers=5) as pool:
    for result in pool.map(lambda values: verify(*values), args):
        print(result, flush=True)
