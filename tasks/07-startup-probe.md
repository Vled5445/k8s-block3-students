# Инструкция. Задание 7 — Startup probe для медленного старта

**Цель:** развести ответственность: startup даёт время на старт,
liveness сторожит уже работающее приложение.

---

## Ход работы

### Шаг 1. Смоделируйте очень медленный старт

В `templates/deployment-readiness.yaml` поставьте
`STARTUP_DELAY: "60"`, а у liveness — `initialDelaySeconds: 5`,
`periodSeconds: 5`, `failureThreshold: 3`. Примените:

```bash
kubectl apply -f templates/deployment-readiness.yaml
kubectl get pods -n demo -w
```

Под не успевает подняться за ~20 секунд проверок — liveness
перезапускает его, и так по кругу. Под никогда не станет Ready.

### Шаг 2. Почините правильно — startupProbe

Заполните пропуски в `templates/deployment-startup.yaml`:
там liveness без большого initialDelay, зато есть `startupProbe`
с `failureThreshold: 30`, `periodSeconds: 5` (до 150 секунд на старт).
Примените:

```bash
kubectl apply -f templates/deployment-startup.yaml
kubectl rollout status deployment/calc-app -n demo --timeout=3m
```

Под спокойно стартует минуту и становится Ready.

### Шаг 3. Подумайте и ответьте письменно

1. Почему просто «поставить liveness initialDelaySeconds: 90» —
   плохое решение? (Что будет с реакцией на зависание потом?)
2. После успеха startupProbe кто продолжает проверять под?
3. Верните `STARTUP_DELAY: "0"`. Какие параметры startupProbe вы бы
   оставили в бою для приложения с типичным стартом 5–10 секунд?

## Что сдать в отчёте

Ответы из шага 3.
