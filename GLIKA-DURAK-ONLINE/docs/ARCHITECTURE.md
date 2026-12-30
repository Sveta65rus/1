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

## 8. Согласованность и восстановление
- Команды идемпотентны по commandId.
- Матч обновляется последовательно, версия увеличивается на каждом принятом действии.
- При reconnect сервер повторно выдаёт персонализированный снимок состояния и допустимые действия.
- Redis используется для координации и временных данных, PostgreSQL — для аккаунтов и долговременной истории.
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
