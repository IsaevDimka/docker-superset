# Apache Superset

Локальный стенд на официальном образе Apache Superset 6.1.0. Для запуска нужны Docker Compose, Make и OpenSSL.

```sh
make init
```

Откройте http://localhost:8088 и войдите под именем `admin`. Пароль можно посмотреть командой `grep '^ADMIN_PASSWORD=' .env`. Файл создаётся при первом запуске. Сохраните его вместе с резервной копией данных, поскольку в нём также находится ключ шифрования Superset.

Метаданные, пользователи и дашборды хранятся в SQLite в Docker-томе `superset_home`. Команды `make docker-stop` и `make docker-down` сохраняют том. Для повторного запуска используйте `make docker-start`, для просмотра журнала — `make logs`.

Порт задаётся переменной `SUPERSET_PORT` в `.env`. После изменения выполните `make docker-up`.
