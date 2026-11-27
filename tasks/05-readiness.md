# Инструкция. Задание 5 — Readiness probe: трафик только в готовые поды

**Цель:** понять разницу между «жив» и «готов», и как readiness
управляет endpoints Service.

---

## Ход работы

### Шаг 1. Задеплойте версию с двумя пробами

Заполните пропуски в `templates/deployment-readiness.yaml`
(2 реплики, liveness + readiness на `/ready`) и `templates/service.yaml`,
примените оба:

```bash
kubectl apply -f templates/deployment-readiness.yaml -f templates/service.yaml
kubectl rollout status deployment/calc-app -n demo
kubectl get endpoints calc-service -n demo     # два IP
```

### Шаг 2. Выключите готовность одного пода

Приложение v3 умеет переключать `/ready` в 503:

```bash
kubectl port-forward deployment/calc-app 5000:5000 -n demo &
curl http://localhost:5000/ready/off
kubectl get pods -n demo                   # READY 1/2 у одного
kubectl get endpoints calc-service -n demo     # остался один IP
```

Под жив (liveness проходит), рестартов нет — но трафик на него
больше не идёт.

### Шаг 3. Верните готовность

```bash
curl http://localhost:5000/ready/on
kubectl get endpoints calc-service -n demo     # снова два IP
```

### Шаг 4. Подумайте и ответьте письменно

1. Чем реакция на провал readiness отличается от реакции на провал
   liveness? Почему readiness не перезапускает под?
2. Приведите пример состояния, когда под жив, но трафик принимать
   не должен (из реальной жизни: кэш, БД, миграции).
3. Почему liveness-пробе нельзя проверять подключение к базе,
   а readiness — можно?

## Что сдать в отчёте

Два вывода `kubectl get endpoints` (до и после), ответы из шага 4.
