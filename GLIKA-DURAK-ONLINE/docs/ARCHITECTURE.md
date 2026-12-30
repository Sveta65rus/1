# Архитектура GLIKA: DURAK ONLINE

## 1. Принципы
- Сервер авторитетен для всех игровых решений.
- Игровые правила не зависят от UI и платформы.
- Клиент получает только разрешённую проекцию состояния.
- Сначала модульный монолит; разделение на сервисы только при доказанной необходимости.
- Игровая комната имеет одного логического владельца, команды обрабатываются последовательно.

## 2. Предлагаемый стек
- Client: React + TypeScript + Vite.
- PWA: Web App Manifest + Service Worker; офлайн-кэш только для оболочки, не для выполнения онлайн-матча.
- Server: Node.js + TypeScript + NestJS (или Fastify внутри Nest).
- Realtime: WebSocket.
- Database: PostgreSQL.
- Ephemeral state, matchmaking and coordination: Redis.
- Deployment: Docker Compose на первом этапе; Caddy/Nginx как reverse proxy.
- Tests: Vitest/Jest для unit, интеграционные тесты API и WebSocket, Playwright для браузерных сценариев.

## 3. Логические модули
- Auth: регистрация, сессии, refresh tokens.
- Profiles: ник, аватар и настройки.
- Rooms: создание, вход, выход и приватные коды.
- Matchmaking: поиск открытого стола.
- Game Engine: чистые функции правил и reducer переходов состояния.
- Game Gateway: WebSocket события, авторизация и маршрутизация.
- Social: друзья и приглашения (после базового MVP).
- Statistics: итоги и история матчей.
- Moderation/Anti-abuse: лимиты, жалобы и блокировки (поэтапно).

## 4. Дерево проекта
```text
GLIKA-DURAK-ONLINE/
  client/
  server/
    src/
      auth/
      profiles/
      rooms/
      matchmaking/
      game/
        engine/
        gateways/
      statistics/
  shared/
    contracts/
    types/
  tests/
    unit/
    integration/
    e2e/
  docs/
```


## 4.1 Группы, приватные комнаты и GLIKA VPN
- Room visibility: `public`, `vpn-members`, `password`.
- Game modes: `throw-in`, `transfer`, `chinese`.
- Public matchmaking exposes only `throw-in`.
- `vpn-members` rooms require a currently valid GLIKA VPN entitlement.
- `transfer` and `chinese` are VPN-gated regardless of room visibility. A password is an invitation barrier, not a bypass for VPN mode restrictions.
- Small private rooms support 2–6 players and numeric codes of 4–8 digits. Persist only an Argon2id (or equivalent reviewed password KDF) hash; compare through a dedicated verifier. Never log the code.
- The room service checks access at create/join/reconnect and before match start. Apply per-IP and per-account throttling to code attempts, plus generic failure responses.
- VPN entitlement must be issued/validated by the GLIKA VPN control plane (signed short-lived token with subject, expiry and audience, or authenticated server-to-server introspection). Never trust a client boolean, local storage value, or IP address as proof of subscription.
- Entitlement revocation/expiry policy must define whether an active match can finish; proposed default: prevent new joins/new matches, but do not eject a player mid-hand.

The Chinese Durak mode is a reserved, VPN-gated mode identifier only. Its exact rules, turn flow, deck variant and tests remain pending a separate rules decision; do not treat it as playable yet.


### Кабинет GLIKA VPN → выдача кода
1. Пользователь входит в личный кабинет GLIKA VPN обычным способом.
2. Отдельный раздел «GLIKA: Дурак Онлайн» отправляет запрос в backend кабинета с его существующей сессией.
3. Backend получает account ID только из проверенной сессии, запрашивает subscription status у собственного billing/subscription слоя и убеждается, что статус active и срок не истёк.
4. Backend генерирует одноразовый 8-значный код, сохраняет HMAC-хеш, VPN account ID, назначение и срок жизни (10 минут), затем один раз возвращает исходный код в UI кабинета.
5. Игрок вводит код в игре. Game backend атомарно погашает код и связывает игровой профиль с VPN account ID.
6. При каждом новом входе в VPN-группу и при запуске VPN-only режима game backend повторно проверяет статус подписки через защищённый server-to-server интеграционный контракт.

Код является одноразовым подтверждением связи аккаунтов, а не заменой постоянной проверки подписки. Для production реализация репозитория кодов должна использовать атомарный SQL update/transaction, а endpoint выдачи — rate limiting, CSRF protection (если используются cookie-сессии) и audit trail без plaintext-кодов.

## 5. Серверное состояние
- Полное состояние матча хранится на сервере.
- Для каждого игрока формируется отдельный PlayerView: собственная рука + публичные данные.
- Никогда не сериализовать полную колоду/руки всех игроков в общий broadcast.
- События имеют matchId, commandId, actorId и expectedStateVersion.
- Обработка команды: аутентификация → проверка членства → проверка версии → проверка правила → атомарное обновление → запись события → отправка персональных представлений.

## 6. Основные доменные типы
- Card: suit + rank + stable cardId.
- Player: playerId, seat, connection status.
- Match: mode, phase, players, deck, trumpSuit, table, discard, active player, version.
- RoomSettings: mode, capacity, privacy, turnTimeout, ruleSetVersion.
- GameCommand: play, defend, take, transfer, finishAttack.
- GameEvent: card played, card defended, transfer, cards taken, cards drawn, player finished, match finished.

## 7. Сетевые события
Client → server:
- room.create / room.join / room.leave
- match.ready
- game.command
- game.resync
- chat.send (после MVP)

Server → client:
- room.updated
- match.started
- game.state (персонализированный)
- game.event (без скрытой информации)
- player.connection
- match.finished
- error

## 8. Согласованность, таймеры и восстановление
- Команды идемпотентны по commandId.
- Матч обновляется последовательно, версия увеличивается на каждом принятом действии.
- При reconnect сервер повторно выдаёт персонализированный снимок состояния и допустимые действия; таймер текущего хода не начинается заново без явного правила комнаты.
- Дедлайн хода хранится долговременно: roomId, playerId, stateVersion, timeoutId, deadlineAt. PostgreSQL-таблица описана в `server/migrations/001_turn_deadlines.sql`.
- `TurnClock` восстанавливает дедлайны при старте процесса и использует локальный setTimeout только как механизм пробуждения. Просроченный ход подтверждается атомарной краткосрочной lease-записью; после успешного перехода deadline закрывается, а незавершённая lease восстанавливается после истечения срока и повторяется.
- `PostgresDurakStore` реализует durable snapshots комнат, журнал команд/событий, проверку версии под `SELECT ... FOR UPDATE`, дедупликацию commandId, атомарное сохранение перехода и дедлайна, атомарный lease claim, восстановление списка активных комнат и reconnect snapshot в `REPEATABLE READ`. Схема — `server/migrations/002_durable_rooms.sql`.
- Reconnect проверяет членство игрока, выдаёт только его `PlayerView` и возвращает прежний deadline; соединение хранится как versioned room-state update и не сбрасывает ход.
- `DurakRoomCoordinator` связывает `applyAction`, `resolveRound`, `resolveTurnTimeout`, `PostgresDurakStore` и `TurnClock`: создание комнаты с начальным дедлайном, команды игроков, переходы раунда, тайм-ауты и reconnect проходят через единый versioned flow.
- При конфликте версии побеждает только одна транзакция; повтор команды с тем же `commandId` возвращает duplicate, а просроченный таймер сверяет актуальный deadline перед применением.
- `createDurakGateway` реализует HTTP health endpoint и WebSocket `/ws`: проверяет Origin, получает principal через внедрённый session/token verifier, проверяет комнату через `canJoinRoom`, принимает join/action/ping, ограничивает размер и частоту сообщений, рассылает каждому игроку его персональный `PlayerView`.
- Gateway не доверяет `playerId` из JSON, а берёт его только из проверенной серверной сессии. Скрытые карты в общем broadcast не передаются: событие `cards-drawn` публикует только количество карт. При последнем отключении игрока сохраняется `connected=false`; reconnect возвращает приватный снимок.
- `createDurakRuntime` собирает настоящий `pg.Pool`, применяет миграции, создаёт `PostgresDurakStore`, восстанавливает `TurnClock` и поднимает WebSocket gateway с переданными host auth/VPN/policy adapters. Host-приложение само вызывает `server.listen(...)`; небезопасного тестового identity fallback нет.
- GitHub Actions поднимает PostgreSQL 16 и реально выполняет SQL-миграции и интеграционные тесты транзакций, конкурентных команд, idempotency, timeout lease, приватного reconnect/event replay и runtime health endpoint. Это подтверждает совместимость адаптера с PostgreSQL, но не означает, что production database уже развёрнута.
- Реальные GLIKA session/JWT verifier, VPN entitlement provider и постоянный источник room policy всё ещё должны быть переданы host-приложением через dependency injection. До production нужны deployment, секреты/TLS, rollback rehearsal, multi-process end-to-end испытания и восстановление после полного рестарта.
- Redis может использоваться для координации/уведомлений, PostgreSQL — для долговременного состояния и дедлайнов.
- Восстановление матча после рестарта сервера должно быть отдельным тестом до production.

## 9. Безопасность
- TLS для HTTP и WebSocket.
- Пароли только в виде стойких хешей через проверенную библиотеку.
- Короткоживущие access tokens и ротация refresh tokens.
- Rate limiting на вход, команды и создание комнат.
- Валидация всех входных сообщений схемами.
- Скрытые карты не включать в общие события, логи и клиентские ошибки.
- Секреты только в переменных окружения/secret store, никогда в Git.

## 10. Развёртывание
Первый этап — отдельный Docker Compose stack и отдельная конфигурация reverse proxy. Не менять существующие сервисы GLIKA VPN и не занимать их порты без согласования. Перед публикацией определить домен, TLS, бэкапы, мониторинг и лимиты ресурсов.

### Локальная PostgreSQL
- `compose.postgres.yml` поднимает изолированный PostgreSQL 16 на порту 55432; volume называется `glika_durak_postgres`. Это только локальная dev-конфигурация, не production deployment.
- `server/.env.example` содержит пример `DATABASE_URL`. Скопировать в `.env` и заменить пароль перед любым совместным использованием.
- Из `GLIKA-DURAK-ONLINE` выполнить `docker compose -f compose.postgres.yml up -d`, затем из `server/` выполнить `npm run db:migrate`.
- `runDurakMigrations` применяет SQL-файлы по порядку, использует PostgreSQL advisory lock и таблицу `durak_schema_migrations`. Повторный запуск безопасен; каждый файл и запись о нём коммитятся одной транзакцией.
- CI поднимает отдельный PostgreSQL 16 service и запускает миграции, unit tests и настоящие PostgreSQL integration tests. Это проверяет SQL/транзакции на реальном сервере, но не заменяет тестирование production backups, TLS, secrets и multi-instance deployment.
