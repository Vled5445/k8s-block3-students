# Kubernetes. Блок 3 — Надёжность и ресурсы

Лабораторная по мотивам блока 3 курса: пробы (liveness / readiness /
startup), requests и limits, QoS-классы, стратегии обновления,
автомасштабирование (HPA). Приложение переживает сбои, обновляется
без простоя и масштабируется под нагрузкой.

**Предусловие:** пройдены блоки 1–2 (Pod, Deployment, Service,
ConfigMap, kubectl, minikube работает).

## Как работать

1. Задания — в `tasks/`, по порядку: `00-setup` … `15-review`.
2. В каждом задании — шаги и контрольные точки. Пропуски
   `<ВПИШИТЕ ...>` в шаблонах из `templates/` заполняете сами.
3. Многие задания просят сначала подумать и ответить, потом чинить —
   не пропускайте эти места, они и есть суть.
4. `slides.html` — презентация с теорией и схемами (открыть в браузере).
5. По каждому заданию в конце написано, что сдать в отчёт.

## Карта заданий

| № | Тема |
|---|---|
| 00 | Проверка окружения, образ v3, metrics-server |
| 01 | Деплой без проб: что умеет self-healing |
| 02 | Зависание: процесс жив, приложение — нет |
| 03 | Liveness probe: лечим зависание |
| 04 | Ловушка liveness: вечные рестарты |
| 05 | Readiness probe: не пускать трафик в неготовый под |
| 06 | Readiness и обновление без простоя |
| 07 | Startup probe для медленного старта |
| 08 | Requests и limits: бронируем ресурсы |
| 09 | OOMKilled: превышение memory limit |
| 10 | CPU throttling: лимит не убивает, а душит |
| 11 | QoS-классы: кого выселят первым |
| 12 | Стратегии обновления и rollback |
| 13 | HPA: масштабирование по нагрузке |
| 14 | Инцидент: приложение флапает в проде |
| 15 | Разбор и финальный челлендж |

## Демо-приложение

`app/` — калькулятор v3 (Flask): `GET /calc?op=mul&a=6&b=7`,
`GET /config` (hostname, pid, версия). Специальные эндпоинты для
опытов: `/crash`, `/hang`, `/ready/on|off`, `/mem?mb=N`, `/cpu?sec=N`.
Порт 5000.

## Если что-то не работает

- `minikube` не отвечает → `minikube start --driver=docker`.
- `ImagePullBackOff` / `ErrImageNeverPull` → образ не загружен в
  minikube: `docker build -t calc-app:v3 app/ && minikube image load calc-app:v3`.
- `kubectl top pod` пишет «metrics not available» →
  `minikube addons enable metrics-server`, подождать 1–2 минуты.
- HPA не масштабируется → сначала проверить, что в Deployment задан
  `resources.requests.cpu` (utilization считается от requests).
- Полный сброс: `kubectl delete namespace demo` (и создать заново).
