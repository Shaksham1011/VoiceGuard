.PHONY: run test serve benchmark

# One-command sample evaluation required by the challenge.
run:
	PYTHONPATH=src python -m voiceguard.cli sample_calls.jsonl --workers 4

test:
	PYTHONPATH=src python -m unittest discover -s tests -v

serve:
	PYTHONPATH=src uvicorn voiceguard.api:app --host 127.0.0.1 --port 8000

benchmark:
	PYTHONPATH=src python -m voiceguard.benchmark --calls 10000 --turns 6
