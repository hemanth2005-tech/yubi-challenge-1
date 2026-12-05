.PHONY: run test bench api docker

run:
python -m pytest -v
python -m src.cli

test:
python -m pytest -v

bench:
python -m src.batch

api:
python -m uvicorn src.api:app --host 0.0.0.0 --port 8000

docker:
docker build -t yubi-bond-engine .
docker run --rm yubi-bond-engine
