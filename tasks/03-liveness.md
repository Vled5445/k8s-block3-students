# Инструкция. Задание 3 — Liveness probe: лечим зависание

**Цель:** научить кластер замечать зависание и лечить его перезапуском.

---

## Ход работы

### Шаг 1. Добавьте liveness-пробу

Заполните пропуски в `templates/deployment-liveness.yaml`
(там появился блок `livenessProbe`) и примените:

```bash
kubectl apply -f templates/deployment-liveness.yaml
kubectl rollout status deployment/calc-app -n demo
```

### Шаг 2. Снова подвесьте приложение

```bash
kubectl port-forward deployment/calc-app 5000:5000 -n demo &
curl http://localhost:5000/hang
kubectl get pods -n demo -w     # наблюдайте
```

Через ~20–30 секунд контейнер перезапустится сам.

### Шаг 3. Найдите причину в событиях

```bash
kubectl describe pod -l app=calc-app -n demo | grep -A8 Events
```

Найдите строку `Liveness probe failed` и `Killing container`.

### Шаг 4. Подумайте и ответьте письменно

1. Почему перезапуск произошёл не мгновенно, а через десятки секунд?
   (Посмотрите на тайминги пробы: periodSeconds, failureThreshold.)
2. Под перезапустился — значит ли это, что зависание «решено»?
   Что было бы, если зависание вызвано багом в коде, который
   воспроизводится каждый час?

## Что сдать в отчёте

Вывод Events с `Liveness probe failed`, ответы из шага 4.
