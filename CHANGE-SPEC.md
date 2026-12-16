# Специфікація сервісу (CHANGE-SPEC.md)

## 1. Контракт даних (CodingTask)

Запис у каталозі має такі поля:
- `id` (`string`, унікальний ідентифікатор, генерується сервісом, наприклад UUID або послідовний `task-<n>`).
- `title` (`string`, 3–120 символів після `strip()`).
- `topic` (`string`, 2–50 символів після `strip()`).
- `difficulty` (`"easy" | "medium" | "hard"`).
- `estimated_minutes` (`integer`, від `5` до `180` включно).

## 2. HTTP-контракт усіх трьох функцій

| Функція | Метод і шлях | Тіло запиту | Успішна відповідь | Помилка / відмова |
|---|---|---|---|---|
| Список записів | `GET /tasks` | — | `200 OK`, JSON-масив об’єктів `CodingTask` | — |
| Ручне створення | `POST /tasks` | JSON `{title, topic, difficulty, estimated_minutes}` | `201 Created`, JSON створеного `CodingTask` з `id` | `422 Unprocessable Entity`, JSON `{status: "rejected", code: "validation_error", reason: ...}` |
| Створення з тексту (AI) | `POST /tasks/from-text` | JSON `{text}` (непорожній рядок, 5–500 символів) | `201 Created`, JSON `{status: "created", task: CodingTask}` | `422 Unprocessable Entity` для `needs_clarification` / `rejected_schema` / `rejected_semantic`; `503 Service Unavailable` для `ai_unavailable` |

### Формат відповіді про відмову на `POST /tasks/from-text`
JSON-об’єкт:
```json
{
  "status": "needs_clarification | rejected_schema | rejected_semantic | ai_unavailable",
  "reason": "Людинозрозуміле пояснення причини",
  "saved": false
}
```

## 3. Контракт AI-компонента

- Вхід: `text: str` (коротке повідомлення користувача).
- Вихід AI-провайдера (внутрішній контракт): словник формату:
  - `{"status": "proposal", "proposal": {"title": ..., "topic": ..., "difficulty": ..., "estimated_minutes": ...}}`
  - або `{"status": "needs_clarification", "reason": ...}`
  - або виняток/збій `AIUnavailableError`.
- **Перевірки сервісу перед збереженням:**
  1. Якщо провайдер повернув `needs_clarification` → HTTP `422`, `status: "needs_clarification"`, сховище не змінюється.
  2. Схемна перевірка: наявність усіх 4 полів, типи, діапазони (`title` 3..120, `topic` 2..50, `difficulty in {"easy","medium","hard"}`, `estimated_minutes` ціле `5..180`, не `bool`). Порушення → HTTP `422`, `status: "rejected_schema"`, сховище не змінюється.
  3. Змістова перевірка:
     - якщо в тексті вказано явне число хвилин (`\b(\d+)\s*хв\b`), воно має збігатися з `estimated_minutes`;
     - якщо в тексті вказано явну складність (`easy|medium|hard`), вона має збігатися з `difficulty`.
     Порушення → HTTP `422`, `status: "rejected_semantic"`, сховище не змінюється.
  4. Якщо AI-провайдер недоступний (`AIUnavailableError` або таймаут) → HTTP `503`, `status: "ai_unavailable"`, сховище не змінюється.
- **Керування тестовою підміною AI-компонента:** через змінну середовища `AI_PROVIDER_MODE`:
  - `mock` (за замовчуванням для детермінованих тестів) — використовує фіксовані відповіді для зафіксованих тестових фраз;
  - `unavailable` — імітує збій моделі (`AIUnavailableError`);
  - `live` — реальний виклик (за наявності конфігурації провайдера; без конфігурації повертає `AIUnavailableError`).

## 4. Критерії приймання (AC)

- **AC-1 (Список і ручне створення):** `GET /tasks` повертає `200` і список задач; `POST /tasks` із валідними полями повертає `201` із новим `id`, а запис з’являється в `GET /tasks` без зміни попередніх записів.
- **AC-2 (Валідація ручного входу):** `POST /tasks` із невалідним полем (наприклад, `estimated_minutes: -5` або `difficulty: "impossible"`) повертає `422` і не змінює ані кількість, ані вміст наявних записів.
- **AC-3 (Успішне AI-створення):** `POST /tasks/from-text` із однозначним текстом повертає `201`, очікувані поля в `task`, додає рівно 1 новий запис у `GET /tasks`.
- **AC-4 (Неповний/неоднозначний текст і хибні пропозиції моделі):**
  - неповний текст → `422` (`needs_clarification`), сховище незмінне;
  - структурно хибна пропозиція → `422` (`rejected_schema`), сховище незмінне;
  - змістовно хибна пропозиція (наприклад, у тексті `25 хв`, модель повернула `52`) → `422` (`rejected_semantic`), сховище незмінне.
- **AC-5 (Збій моделі й незалежність ручного шляху):** за `AI_PROVIDER_MODE=unavailable` запит `POST /tasks/from-text` повертає `503` (`ai_unavailable`) без зміни даних, а `POST /tasks` і `GET /tasks` продовжують працювати штатно.

## 5. Матриця перевірки

| Критерій | Сценарій | Автоматичний тест сервісу (`tests/`) | Сценарій другого notebook (`02_api_verification.ipynb`) | Незалежне очікування |
|---|---|---|---|---|
| AC-1 | Список і початковий стан | `test_list_tasks_initial` | `Список і початковий стан` | HTTP `200`, JSON-масив |
| AC-1 | Ручне створення | `test_manual_create_success` | `Ручне створення` | HTTP `201`, новий `id`, приріст +1, поля збігаються |
| AC-2 | Хибний ручний вхід | `test_manual_create_invalid_rejected` | `Хибний ручний вхід` | HTTP `422`, список до == список після |
| AC-3 | Коректна AI-пропозиція | `test_ai_create_success` | `Коректна AI-пропозиція` | HTTP `201`, `status="created"`, приріст +1 |
| AC-4 | Неповний/неоднозначний текст | `test_ai_incomplete_needs_clarification` | `Неповний або неоднозначний текст` | HTTP `422`, `status="needs_clarification"`, список незмінний |
| AC-4 | Структурно хибна пропозиція | `test_ai_rejected_schema` | `Структурно хибна пропозиція` | HTTP `422`, `status="rejected_schema"`, список незмінний |
| AC-4 | Змістовно хибна пропозиція | `test_ai_rejected_semantic` | `Змістовно хибна пропозиція` | HTTP `422`, `status="rejected_semantic"`, список незмінний |
| AC-5 | Збій моделі й ручний шлях | `test_ai_unavailable_and_manual_works` | `Збій моделі й незалежний ручний шлях` | HTTP `503`, `status="ai_unavailable"`, потім ручне `201` і `GET 200` |
| — | Жива інтеграція через сервіс | — | `Жива інтеграція через сервіс` | `not_run` (немає локальної/хмарної LLM) |
