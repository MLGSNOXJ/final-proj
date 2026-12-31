Делал только Бережнов Артём

# Iris API

Учебный сервис определяет вид ириса по длине и ширине чашелистика и лепестка в сантиметрах. При запуске scikit-learn загружает встроенный набор Iris и обучает дерево решений глубиной до 3. Скачивать данные или веса отдельно не нужно. Модель обучена на всей выборке, качество на независимых данных не оценивалось.

## Запуск

Нужны Docker с Compose v2, Bash, OpenSSL, curl и Python 3 для разбора JSON. В каталоге проекта один раз создайте .env. Сохраните его при последующих запусках, поскольку PostgreSQL задаёт пароль при создании тома.

```bash
umask 077
for name in POSTGRES_PASSWORD API_PASSWORD JWT_SECRET; do
  echo "$name=$(openssl rand -hex 32)"
done > .env
docker compose up -d --build
docker compose logs -f api
```

После сообщения Application startup complete нажмите Ctrl+C для выхода из просмотра логов. Откройте [Swagger UI](http://localhost:8000/docs). Описание доступно по [GET /info](http://localhost:8000/info).

Если сборщику нужен локальный центр сертификации, в Linux можно передать доверенные сертификаты только на время сборки.

```bash
docker build --secret id=ca,src=/etc/ssl/certs/ca-certificates.crt -t iris-api .
docker compose up -d
```

Compose передаёт DATABASE_URL и ждёт готовности PostgreSQL. При каждом старте API выполняется `alembic upgrade head`. Вручную на пустой или существующей базе выполните `docker compose run --rm api alembic upgrade head`. Начальная история пуста. Для загрузки первой записи выполните запрос ниже.

## Прогноз и история

```bash
base=http://localhost:8000
curl "$base/forward" --json '{"sepal_length":5.1,"sepal_width":3.5,"petal_length":1.4,"petal_width":0.2}'
```

Ответ HTTP 200 на новой базе

```json
{"id":1,"features":{"sepal_length":5.1,"sepal_width":3.5,"petal_length":1.4,"petal_width":0.2},"species":"setosa"}
```

FastAPI проверяет тело по схеме Flower из app/schemas.py. В app/main.py зависимость Depends открывает сессию из app/db.py. Функция predict в app/service.py передаёт признаки дереву, сохраняет результат через ORM и фиксирует транзакцию. Перед отправкой FastAPI проверяет результат по схеме Result.

```bash
curl "$base/history?species=setosa&limit=2&offset=0"
curl "$base/history?species=setosa&limit=2&offset=2"
```

Фильтр по виду применяется до сортировки по возрастанию id и выбора страницы. Допустимы limit от 1 до 100 и offset от 0. Без совпадений ответ равен [].

## Удаление

Подставьте id полученного прогноза. Первый DELETE вернёт 401, история останется прежней. JWT администратора действует час. Зависимость current_user проверяет подпись и срок действия. Успешное удаление возвращает 204, повторное 404. При недостаточных правах сервер вернёт 403.

```bash
source .env
id=1
curl -i -X DELETE "$base/history/$id"
curl "$base/history"
token=$(curl -fsS "$base/token" --json "{\"username\":\"admin\",\"password\":\"$API_PASSWORD\"}" |
  python3 -c 'import json,sys; print(json.load(sys.stdin)["access_token"])')
curl -i -X DELETE "$base/history/$id" -H "Authorization: Bearer $token"
docker compose restart api
curl --retry 20 --retry-connrefused --retry-delay 1 "$base/history"
```

После перезапуска удалённой записи нет. Команда `docker compose down` остановит сервис и сохранит том базы.

## Тесты

```bash
docker compose run --rm --no-deps api python -m pytest -q -p no:cacheprovider
```

Каждый тест TestClient создаёт временную SQLite и использует отдельные учётные данные. Проверяются описание, прогноз, ошибки валидации, страницы истории, JWT и удаление.
