# Инструкция. Задание 9 — OOMKilled: превышение memory limit

**Цель:** увидеть, что memory limit — жёсткий: превысил — убили.

---

## Ход работы

### Шаг 1. Поставьте маленький лимит памяти

В `templates/deployment-resources.yaml` измените
`limits.memory` на `"64Mi"` и примените:

```bash
kubectl apply -f templates/deployment-resources.yaml
kubectl rollout status deployment/calc-app -n demo
```

### Шаг 2. Съешьте память сверх лимита

Приложение v3 умеет выделять память по запросу:

```bash
kubectl port-forward deployment/calc-app 5000:5000 -n demo &
curl "http://localhost:5000/mem?mb=100"
kubectl get pods -n demo
```

Почти сразу контейнер убит. Посмотрите причину:

```bash
kubectl describe pod -l app=calc-app -n demo | grep -E "Last State|Reason|Exit Code" -A2
kubectl get pod -l app=calc-app -n demo -o jsonpath='{.items[0].status.containerStatuses[0].lastState}'
```

### Шаг 3. Подумайте и ответьте письменно

1. Что означает `OOMKilled` и код выхода 137? Кто убил процесс —
   Kubernetes или ядро Linux?
2. Почему память нельзя «задросселировать», как CPU?
3. Как подобрать разумный memory limit для реального приложения?
   (Подсказка: `kubectl top pod` под нагрузкой + запас.)

### Шаг 4. Верните нормальный лимит

`limits.memory: "128Mi"`, примените, убедитесь, что под стабилен.

## Что сдать в отчёте

Вывод Last State с OOMKilled, ответы из шага 3.
