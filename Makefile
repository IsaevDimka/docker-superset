.DEFAULT_GOAL := help
.PHONY: help init docker-up docker-start docker-stop docker-down logs

help:
	@echo "make init | docker-up | docker-start | docker-stop | docker-down | logs"

.env:
	@umask 077; key=$$(openssl rand -hex 42) && password=$$(openssl rand -hex 20) && printf 'SUPERSET_SECRET_KEY=%s\nADMIN_PASSWORD=%s\nSUPERSET_PORT=8088\n' "$$key" "$$password" > $@

init docker-up docker-start: .env
	docker compose up -d --wait

docker-stop:
	docker compose stop

docker-down:
	docker compose down

logs:
	docker compose logs -f superset
