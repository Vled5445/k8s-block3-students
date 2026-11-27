# Инструкция. Задание 15 — Разбор и финальный челлендж

**Цель:** собрать всё вместе и закрепить.

---

## Часть 1. Разбор инцидента (устно/письменно)

1. Какие три слоя диагностики вы прошли? В каком порядке и почему?
2. Какая поломка была самой неочевидной? Почему?
3. Какие сигналы (kubectl get/describe/logs) оказались самыми
   информативными?

## Часть 2. Финальный челлендж (20–25 минут)

С чистого листа (`kubectl delete namespace demo`, создать заново)
приведите calc-app v3 в «продуктивный вид»:

- Deployment: 2 реплики, RollingUpdate без простоя;
- все три пробы (startup — с запасом, readiness на `/ready`,
  liveness на `/health`);
- resources: requests cpu 100m / memory 64Mi, limits cpu 500m /
  memory 128Mi;
- Service ClusterIP;
- HPA: 50% CPU, min 2, max 4.

Критерии приёмки:

```bash
kubectl get pods,hpa -n demo                 # всё Ready, TARGETS виден
kubectl port-forward svc/calc-service 5000:80 -n demo &
curl http://localhost:5000/health            # 200
curl http://localhost:5000/hang              # подвесили один под...
kubectl get pods -n demo                     # ...и кластер его вылечил
```

## Часть 3. Вопросы на выход

1. Чем liveness отличается от readiness по реакции кластера?
2. OOMKilled vs throttling — в чём разница?
3. QoS-классы: кто первый на выселение?
4. Что нужно для rolling update без простоя?
5. Без чего не работает HPA?

## Что сдать в отчёте

Манифесты челленджа + вывод критериев приёмки.
