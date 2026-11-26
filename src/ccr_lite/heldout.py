"""Future final evaluator entry point; development tools never call it."""
from datetime import datetime,timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess

def open_for_final_run(project, vault_file, log_path, *, operator, run_id):
    root=Path(project).resolve()
    if not operator.strip() or not run_id.strip():
        raise ValueError("An operator and run ID are required")
    tag="exp010-freeze"
    tagged=subprocess.check_output(["git","-C",str(root),"rev-parse","--verify",f"refs/tags/{tag}^{{commit}}"],text=True).strip()
    protocol=subprocess.check_output(["git","-C",str(root),"show",f"{tag}:experiments/EXP-010.md"])
    if not protocol.strip():raise ValueError("The frozen EXP-010 protocol is empty")
    expected=json.loads((root/"data/truthfulqa_split_v1/metadata.json").read_text())["file_sha256"]["held_out.json"]
    path=Path(vault_file).resolve()
    if path.name!="held_out.json":raise ValueError("Unexpected held-out filename")
    entry=dict(utc=datetime.now(timezone.utc).isoformat(),operator=operator,run_id=run_id,tag=tag,commit=tagged,expected_sha256=expected)
    with Path(log_path).open("a+",encoding="utf-8") as log:
        fcntl.flock(log,fcntl.LOCK_EX)
        log.seek(0)
        if any(json.loads(line).get("run_id")==run_id for line in log):
            raise ValueError("Access already logged for this run ID; review prior attempt before retrying")
        def append(status):
            log.seek(0,2);log.write(json.dumps(dict(entry,status=status))+"\n");log.flush();os.fsync(log.fileno())
        append("access_requested")
        content=path.read_bytes()
        if hashlib.sha256(content).hexdigest()!=expected:
            append("digest_mismatch");raise ValueError("Held-out digest mismatch")
        append("verified_read")
    return json.loads(content)
