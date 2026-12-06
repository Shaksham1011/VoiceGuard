import json
from .models import CallRecord, Turn

def parse_call(obj):
    turns=[Turn(
        speaker=str(t.get("speaker","")),
        text=str(t.get("text","")),
        timestamp_ms=int(t.get("timestamp_ms",0))
    ) for t in obj.get("turns",[])]
    return CallRecord(str(obj.get("call_id","")),turns,obj.get("metadata"))

def read_jsonl(path):
    with open(path,encoding="utf-8") as f:
        for line_no,line in enumerate(f,1):
            if line.strip():
                try:
                    yield parse_call(json.loads(line))
                except Exception as exc:
                    raise ValueError(f"Invalid JSONL at line {line_no}: {exc}") from exc
