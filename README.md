# Лабораторна робота 1: Каталог навчальних задач із програмування

Невеликий HTTP-сервіс (FastAPI) для каталогу навчальних задач із програмування з трьома функціями: ручне створення запису, перегляд списку та створення запису з короткого тексту через AI-компонент із двоступеневою перевіркою (схема + зміст) перед збереженням.

---

## Інструкція запуску та відтворення

### 1. Встановлення залежностей
Робоча тека: корінь репозиторію (`coding-tasks-catalog-lab1`).

```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
```

### 2. Перший дослід (`notebooks/01_experiment.ipynb`)
Відкрийте та виконайте `notebooks/01_experiment.ipynb` у середовищі `.venv` (не потребує запущеного сервера або ключа API; жива LLM позначена як `not_run`).

### 3. Автоматичні тести сервісу
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
Тести використовують ізольоване тимчасове сховище (`tmp_path`) і контрольовані відповіді AI-компонента (`AI_PROVIDER_MODE=mock` та `unavailable`).

### 4. Запуск HTTP API та перевірка другим notebook (`notebooks/02_api_verification.ipynb`)
Підготуйте окреме тестове сховище та запустіть два екземпляри сервера у двох терміналах:

**Термінал 1 (основний прогін із підготовленими відповідями `mock`, порт 8000):**
```powershell
$env:TASKS_STORAGE_PATH = "data/verify_tasks.json"
$env:AI_PROVIDER_MODE = "mock"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**Термінал 2 (контрольований збій моделі `unavailable`, порт 8001):**
```powershell
$env:TASKS_STORAGE_PATH = "data/verify_tasks.json"
$env:AI_PROVIDER_MODE = "unavailable"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Після запуску серверів виконайте `notebooks/02_api_verification.ipynb` зверху вниз. Для повторного повного проходу зупиніть сервери та видаліть тестовий файл сховища:
```powershell
Remove-Item data\verify_tasks.json -ErrorAction SilentlyContinue
```

---

## Звіт за лабораторною роботою

### 1. Вибір задачі та зв’язок із попередніми темами
- **Предметна область (тема № 20):** каталог навчальних задач із програмування (`title`, `topic`, `difficulty`, `estimated_minutes`).
- **Вибір AI-рішення:** прості правила працюють на шаблонних текстах із явними ключовими словами (`тема ...`, `easy`, `15 хв`), але не справляються з перефразуваннями («легенька задачка на пів години»). Водночас LLM не можна давати прямого доступу до сховища, оскільки вона може вигадати відсутні поля або повернути число, що суперечить тексту (`52` замість `25`).
- **LLM як програмний компонент:** контракт обмежує модель пропозицією JSON, а сервіс виконує схемну (`validate_ai_proposal`) та змістову перевірку перед збереженням.
- **SDD:** специфікація всіх трьох функцій, контракти та матриця перевірки зафіксовані в Git до появи першого коду сервісу.

### 2. Хронологія SDD

| Фаза | Файл / розділ | Посилання на коміт (історична версія) | Що перевірено / вирішено |
|---|---|---|---|
| 1. Дослід | [notebooks/01_experiment.ipynb](https://github.com/kksand3r/coding-tasks-catalog-lab1/blob/7a3ebd2/notebooks/01_experiment.ipynb) | [`7a3ebd2`](https://github.com/kksand3r/coding-tasks-catalog-lab1/commit/7a3ebd2) | Зафіксовано 10 синтетичних випадків, порівняно правила та LLM (`V1` vs `V2`), виявлено необхідність змістової перевірки чисел та статусу `needs_clarification`. |
| 2. Специфікація (`constitution`, `specify`) | [specs/CONSTITUTION.md](https://github.com/kksand3r/coding-tasks-catalog-lab1/blob/3d1671a/specs/CONSTITUTION.md), [CHANGE-SPEC.md](https://github.com/kksand3r/coding-tasks-catalog-lab1/blob/3d1671a/CHANGE-SPEC.md) | [`3d1671a`](https://github.com/kksand3r/coding-tasks-catalog-lab1/commit/3d1671a) | Визначено всі 3 ендпоінти, коди HTTP, формат відмов, критерії AC-1..AC-5 та матрицю перевірки до написання коду. |
| 3. Уточнення, план, задачі (`clarify`, `plan`, `tasks`) | [specs/PLAN-AND-TASKS.md](https://github.com/kksand3r/coding-tasks-catalog-lab1/blob/5a8b481/specs/PLAN-AND-TASKS.md) | [`5a8b481`](https://github.com/kksand3r/coding-tasks-catalog-lab1/commit/5a8b481) | Зафіксовано формат JSON-сховища (`TASKS_STORAGE_PATH`), кастомний 422-контракт, архітектуру модулів `app/` і задачі T1–T4. |
| 4. Реалізація й тести (`implement`) | [app/](https://github.com/kksand3r/coding-tasks-catalog-lab1/tree/44aa3b7/app), [tests/test_api.py](https://github.com/kksand3r/coding-tasks-catalog-lab1/blob/44aa3b7/tests/test_api.py) | [`44aa3b7`](https://github.com/kksand3r/coding-tasks-catalog-lab1/commit/44aa3b7) | Реалізовано FastAPI-сервіс, валідатор, сховище та 9 автотестів (`pytest`: 9 passed), включно з тестом чутливості валідатора. |
| 5. Зовнішня перевірка та звірка (`converge`) | [notebooks/02_api_verification.ipynb](https://github.com/kksand3r/coding-tasks-catalog-lab1/blob/cb31d0a/notebooks/02_api_verification.ipynb), [README.md](https://github.com/kksand3r/coding-tasks-catalog-lab1/blob/cb31d0a/README.md) | [`cb31d0a`](https://github.com/kksand3r/coding-tasks-catalog-lab1/commit/cb31d0a) | Виконано HTTP-перевірку проти запущених серверів: 8 детермінованих сценаріїв `passed`, жива інтеграція `not_run`. |

Остаточно подана версія роботи: гілка `main` (посилання на коміти вище).

### 3. Результати першого notebook (`notebooks/01_experiment.ipynb`)
- На 10 фіксованих випадках просте правило впоралося лише з шаблонними записами, тоді як підготовлені відповіді `V2` (з явною забороною вигадувати відсутні дані) забезпечили 10/10 збігів із очікуваннями (порівняно з 8/10 у `V1`, де модель вигадала поля для `C07` і `C08`).
- Детерміновані тести контракту підтвердили перехоплення як структурної (`C10`: `difficulty="extreme"`), так і змістової (`C09`: `52` замість `25 хв`) помилки. Живий виклик LLM позначено `not_run`.

### 4. Автоматичні тести сервісу (`tests/test_api.py`)
- Команда: `.\.venv\Scripts\python.exe -m pytest -v`
- Підсумок: **9 passed** (покрито AC-1..AC-5, а також `test_validator_sensitivity_to_wrong_number`, який доводить чутливість перевірки до змістової розбіжності `45` vs `40 хв` за валідної схеми).

### 5. Результати другого notebook (`notebooks/02_api_verification.ipynb`)
- Адреси API: `http://127.0.0.1:8000` (`AI_PROVIDER_MODE=mock`) та `http://127.0.0.1:8001` (`AI_PROVIDER_MODE=unavailable`).
- Підсумок сценаріїв: **passed: 8, failed: 0, not_run: 1**.
  - Пройдено: початковий список (`200`), ручне створення (`201`, +1 запис), хибний ручний вхід (`422`, без змін), коректна AI-пропозиція (`201`, +1 запис), неповний текст (`422 needs_clarification`, без змін), структурно хибна пропозиція (`422 rejected_schema`, без змін), змістовно хибна пропозиція (`422 rejected_semantic`, без змін), збій моделі й незалежний ручний шлях (`503 ai_unavailable` без змін, потім ручне `201`).
  - `not_run`: жива інтеграція через сервіс (у середовищі відсутні локальна Ollama та ключ зовнішнього провайдера).

### 6. Завершальна звірка (`converge`) та висновок
- Усі вимоги `CHANGE-SPEC.md` (AC-1..AC-5) реалізовано без розширення межі трьох функцій.
- Перевірки кодом підтвердили, що: (а) жоден відхилений або збійний запит не змінює ні кількості, ні вмісту попередніх записів; (б) ручний шлях залишається повністю працездатним під час збою AI-компонента; (в) жива інтеграція чесно зафіксована як `not_run` і потребує підключення реального провайдера у `app/ai_provider.py` для отримання живого доказу.
