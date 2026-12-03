.DEFAULT_GOAL := help
.PHONY: help init docker-up docker-start docker-stop docker-down logs

help:
	@echo "make init | docker-up | docker-start | docker-stop | docker-down | logs"

.PHONY: env
env:
	sh demo/env.sh

init docker-up docker-start: env
	docker compose up --build -d --wait

docker-stop:
	docker compose stop

docker-down:
	docker compose down

logs:
	docker compose logs -f superset
