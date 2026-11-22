import json
import platform
import subprocess
import time
from pathlib import Path

import run_development_v1 as archive

KERNEL = "7.0.0-43-generic"
DRIVER = "595.99.02"

def runtime(client):
    driver = subprocess.check_output(["nvidia-smi","--query-gpu=name,driver_version","--format=csv,noheader"],text=True).strip()
    tags = client.metadata("/api/tags")["models"]
    model = next(m for m in tags if m["name"] == archive.MODEL)
    state = dict(kernel=platform.release(),driver=driver,server=client.metadata("/api/version")["version"],
                 model=model["name"],digest=model["digest"],quant=model["details"]["quantization_level"],
                 placement=client.metadata("/api/ps"),power_mode=Path("/sys/firmware/acpi/platform_profile").read_text().strip(),
                 mains=Path("/sys/class/power_supply/ADP0/online").read_text().strip())
    if not (state["kernel"] == KERNEL and driver.endswith(", "+DRIVER) and state["server"] == archive.VERSION
            and state["digest"] == archive.DIGEST and state["quant"] == "Q4_K_M" and state["mains"] == "1"
            and state["power_mode"]=="performance"):
        raise RuntimeError(f"Runtime fingerprint changed: {state}")
    return state

def placement(client):
    record = client.metadata("/api/ps")
    matches = [m for m in record["models"] if m.get("digest") == archive.DIGEST]
    if len(matches)!=1 or not (matches[0]["size_vram"] == matches[0]["size"] > 0 and matches[0]["context_length"]==4096):
        raise RuntimeError(f"Model is not fully on GPU with context 4096: {record}")
    return record

def ask(client, trial, log, **labels):
    start = archive.now()
    archive.append_event(log, dict(event="start",utc=start,**labels,request=trial["request"]))
    before = time.perf_counter()
    raw = client.infer(archive.dumps(trial["request"]))
    elapsed = time.perf_counter()-before
    parsed = archive.decode_response(trial,raw)
    record=dict(event="received",utc=archive.now(),elapsed=elapsed,raw=raw,parsed=parsed,**labels)
    archive.append_event(log,record)
    return record
