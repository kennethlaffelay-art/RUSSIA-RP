RUSSIA RP — защищённый адаптер Mini App к CRMP

Статус: готовый изолированный backend-модуль с проверками. Это НЕ заявление,
что API уже установлен на VPS. Действующий /root/Russia RP Bot/server.mjs,
его .env/Caddy/systemd и SSH-доступ пока не получены. В рабочую игровую БД,
записи игроков, VPS и действующий backend этот модуль сам не вносил изменений.
Согласованный игровой адаптер находится в ../game; фактическое развёртывание
потребует отдельного read-only пользователя, очереди и доступа к backend-хосту.

Что реализовано

Проверка Telegram initData по HMAC-SHA256: decoded-поля сортируются, исключён
только hash; signature остаётся частью HMAC. Есть проверка auth_date300секунд,
дубликатов, подделки и replay;52-битные TelegramID не обрезаются до int32.
Привязки хранятся в закрытой SQLite backend, а не localStorage/игровых таблицах.
Непрозрачная HttpOnly/Secure/SameSite=Strict cookie, CSRF и точный Origin
защищают обращения. Клиенту возвращаются только его подтверждённые аккаунты.

Код привязки — ровно6 ASCII-цифр, CSPRNG, срок5минут. В очереди/SQL нет rawOTP,
передаётся HMAC от него. В собственной SQLite хранится lookup с дополнительным
backend-only pepper. Нужны подтверждения из игры и Mini App, затем свежая
повторная проверка текущего game boot/account/session_epoch по отдельному nonce.
До validate связи не существует. Уникальность account/server и лимит аккаунтов
проверяются атомарно внутри SQLite-транзакции; повтор не создаёт вторую связь.
Disconnect/new challenge/GMX отменяют неподтверждённое состояние. Положительные
подтверждения живут максимум60секунд. Есть пределы попыток и создания кодов.

Игровые данные читаются только статическими параметризованными SELECT:
статистика, кошельки, дополнительные счета, транспорт, недвижимость, бизнесы,
АЗС, аренда/отели, сезонный BattlePass и потенциальные админские права.
Значения секретных колонок, пароля/PIN/IP/email/телефона не читаются и не выдаются.
Сохранённые MyISAM-кошельки не выдаются за общий атомарный/live-снимок.
Ошибка БД возвращает503, демо-статистика и фиктивные нулевые балансы отсутствуют.
accounts.online не используется: online/sessionAuthorized остаются null.
Глобальный подписанный heartbeat доказывает только работу bridge-сервиса.
Денежных записей, выдачи доната/админки и HTTP-выполнения команд здесь нет.

Источники полей и каталогов

Каталог проверен по текущему исходнику70009a2b… и неизменённым admin/BattlePass
include-файлам.55 команд /ahelp,212 названий транспорта, типы домов и бизнесов
находятся в catalog.json с SHA256 источников. Например411=Aston Martin DB11.
Классы машин и универсальная классификация жилья не выдумываются: classLabel
остаётся null. Текстовых улиц в MySQL нет; address.street=null до безопасного
экспорта публичных меток из russia_markers_v1.db. Неизвестный тип/модель
сохраняет ID, имя/null. Это не меняет цены или классы в самом игровом моде.

Supreme, Career и legacy разделены. Текущее CareerLoad сбрасывает native-admin
до авторизации, поэтому старые accounts.admin/prefix не считаются источником
актуальных Supreme-прав и дополнительный GRANT на них не требуется.
PIN/session/target-проверки доступны только игре; availableNow=null.
Игровой VIP, BattlePass и будущий тариф Mini App — отдельные сущности.
Полноценная публичная отвязка/перепривязка ещё не включена: для неё также нужно
повторное доказательство обеих сторон. Оплаты/тарифы/webhooks не активируются.

Сборка и конфигурация

Нужен Node>=22.13 со встроенным node:sqlite; проверялся Node24.22.3.
npm ci --ignore-scripts
npm test
mysql2 закреплён на3.26.1 в package-lock.json. Тесты используют синтетические
данные/ключи и собственные локальные HTTP/SQLite экземпляры, а не игроков.

Скопируйте miniapp.env.example в приватный backend.env на хосте, права0600.
Каталог SQLite создаётся заранее с правами0700; пример использует
/var/lib/russia-rp-miniapp/state.sqlite, вне каталога раздачи Mini App/webroot.
Пустые настройки не заменяются игровыми учётными данными и не дают demo fallback.
BOT_TOKEN остаётся только в backend.env. Все3 ключа — РАЗНЫЕ64 lowercase hex
ASCII-символа; Node/Pawn используют строку как64 ASCII-байта, НЕ hex-decoded32.
GAME_BRIDGE_KEY — подпись конвертов backend/game.
CHALLENGE_LOOKUP_KEY — HMAC(exact6digits), backend/game.
LINKING_PEPPER — дополнительная защита lookup в SQLite, только backend.

Для MySQL нужны отдельно DB_* (строго SELECT игровой проекции) и BRIDGE_DB_*
(SELECT/DELETE inbox,SELECT/INSERT/DELETE outbox новой отдельной базы).
Перед запуском сервиса проверяются CURRENT_USER/CURRENT_ROLE/DATABASE и
безопасные information_schema метаданные на одном соединении. DB_USER должен
быть rrp_miniapp_ro: старые игровые/root учётные данные не принимаются.
Разрешены только точные SELECT-гранты колонок12 таблиц из исходного шаблона,
без GRANT OPTION, schema/table-wide прав, дополнительных колонок и ролей.
Глобально допустим только негрантируемый USAGE; видимые PUBLIC-права также
проверяются. Ошибка/недоступность метаданных закрывает запуск с
GAME_DB_ROLE_REJECTED до открытия API/старта очереди. Дополнительно запрос
SELECT password FROM accounts LIMIT0 обязан завершиться отказом1142/1143:
он не читает значения/строки, но обнаруживает скрытый PUBLIC/table-wide SELECT.
Отсутствующая таблица/колонка или другая ошибка не считаются безопасным отказом.
SHOW GRANTS, mysql.*, auth-хеши и реальные записи игроков не читаются. Проверка
рассчитана на целевую MariaDB10.11+/11.8; права проверяются при каждом старте.
Важно: ограниченный information_schema может скрывать унаследованные PUBLIC
права. Эта проверка НЕ доказывает отсутствие всех эффективных прав записи,
proxy/routine-грантов или настройку firewall/sourceIP. Администратор БД должен
отдельно проверить/убрать PUBLIC и прочие наследуемые права при создании роли.
Игровая роль очереди: INSERT miniapp_game_requests, SELECT miniapp_game_responses.
bridge-schema.sql применяется АДМИНИСТРАТОРОМ только в НОВОЙ выделенной базе.
Не применять его в игровой схеме. Runtime-роли не получают CREATE/ALTER/GRANT.
Колонки request/response — ASCII; queue_seq задаёт FIFO. Сырые коды и ключи
никогда не включать в SQL-лог или полный лог команд.

TLS проверяется до аутентификации. DB_HOST может быть IP/tunnel endpoint,
но DB_SSL_SERVER_NAME должен быть проверенным DNS-именем сертификата провайдера.
config.mjs устанавливает mysql2.host=TLSname и отдельный TCPstream до DB_HOST:
это сохраняет hostname verification даже при подключении поIP. CA берётся из
DB_SSL_CA_FILE или доверенного системного набора. rejectUnauthorized/verifyIdentity
всегда true. Непроверенный self-signed сертификат, IP с несовпадающим именем
или наблюдённый TOFU fingerprint не включают незащищённый запасной маршрут.

Варианты подключения к действующему приложению

1. Когда реальный server.mjs доступен: импортировать createIntegration из
   integration.mjs, вызвать start(), перед существующим handler выполнять
   if(await integration.handle(req,res))return; старый bot/static handler
   оставить работающим. Приведён только интерфейс, неизвестный server.mjs
   автоматически не переписывается.
2. Отдельный loopback companion:
   node --env-file=/PRIVATE/backend.env standalone.mjs --check-config
   node --env-file=/PRIVATE/backend.env standalone.mjs
   MINIAPP_API_PORT по умолчанию3101, слушает ТОЛЬКО127.0.0.1.
   В текущий HTTPS site Caddy добавить маршрут /api/crmp/v1/* к127.0.0.1:3101,
   сохранив существующие bot/webhook/static routes. Prefix НЕ удалять:
   применять handle/reverse_proxy, не handle_path. Домен менять не требуется.
   Действующий Caddy в этой среде не проверен и не изменён.

MINIAPP_LINKING_ENABLED=false по умолчанию. Выдача кодов запрещена до явного
включения, здоровой очереди и свежего подписанного Game heartbeat. Не ставить
true, покаSQL роли/команда/ключи и фактический обмен не проверены.
Развёртывать один backend writer на этот SQLite-файл; распределённые реплики
с разными файлами состояния не поддерживаются.

HTTP API, всё на одном origin

POST /api/crmp/v1/session {"initData":"исходная строка Telegram"}
GET  /api/crmp/v1/session — текущий профиль/CSRF/срок/лимиты/features.
POST /api/crmp/v1/session/logout {} — требует X-Rrp-Csrf.
GET  /api/crmp/v1/accounts — только подтверждённые собственные аккаунты.
GET  /api/crmp/v1/accounts/ACCOUNT_ID — только если backend link принадлежитTG.
POST /api/crmp/v1/link-challenges {} — возвращает код один раз своемуTG.
GET  /api/crmp/v1/link-challenges/ID — состояние, ID/ник заявленного игрока.
POST /api/crmp/v1/link-challenges/ID/confirm {} — согласиеTG, X-Rrp-Csrf.
DELETE /api/crmp/v1/link-challenges/ID {} — отмена своей незавершённой заявки.
GET  /api/crmp/v1/health — реальная проверка DB SELECT1 и флаги возможностей.
Все изменяющие запросы требуют точный Origin и JSON. Все авторизованные
обращения, ВКЛЮЧАЯ GET/session и чтение аккаунтов, требуют X-Rrp-Csrf текущей
проверенной сессии. POST/session и публичный health — исключения.
Параметры запроса не используются; не помещать initData/OTP в URL.

client-api.js — адаптер для существующего интерфейса. Он всегда проверяет
текущий Telegram initData, в том числе при смене Telegram-аккаунта. Он не
берёт владение из старого localStorage. UI должен вывести server/ID/ник
заявленного игрока и получить явное подтверждение до confirmLink().
Для текстов использовать textContent/setGameText, не innerHTML. При ошибке
показывать недоступность сервиса, не старые демо-данные. Пустой initData
требует открыть Mini App через Telegram. Через300секунд исходный initData
нужно получить заново открытием Mini App, действующая сессия живёт15минут.
До/после смены личности UI должен очищать ранее показанные карточки. Адаптер
сбрасывает состояние перед connect, блокирует чтение до успеха, отменяет старые
запросы и отвергает ответы другой auth-generation. Неуспешная same-origin
POST/session аннулирует старую cookie-сессию. Даже если старый Set-Cookie
задержится в сети, CSRF-binding чтения блокирует выдачу данных другогоTG.

Проверенные первичные документы

https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app
https://nodejs.org/docs/latest-v24.x/api/sqlite.html
https://sidorares.github.io/node-mysql2/docs/documentation/ssl
https://raw.githubusercontent.com/sidorares/node-mysql2/master/lib/base/connection.js
https://mariadb.com/docs/server/reference/system-tables/information-schema/information-schema-tables/information-schema-column_privileges-table
https://mariadb.com/docs/server/reference/sql-functions/secondary-functions/information-functions/current_role
