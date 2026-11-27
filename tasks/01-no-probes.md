# Инструкция. Задание 1 — Деплой без проб: что умеет self-healing

**Цель:** вспомнить, что Kubernetes умеет сам (перезапуск упавшего
процесса), и увидеть границу этого умения.

---

## Ход работы

### Шаг 1. Задеплойте приложение без проб

Заполните пропуски в `templates/deployment-v3.yaml` и примените:

```bash
kubectl apply -f templates/deployment-v3.yaml
kubectl rollout status deployment/calc-app -n demo
kubectl port-forward deployment/calc-app 5000:5000 -n demo &
curl http://localhost:5000/config
```

Запишите `pid` и `hostname` из ответа.

### Шаг 2. «Убейте» приложение

```bash
curl http://localhost:5000/crash     # процесс завершается аварийно
sleep 3
curl http://localhost:5000/config
kubectl get pods -n demo
```

Приложение снова отвечает. Сравните `pid` с записанным, посмотрите
на колонку RESTARTS.

### Шаг 3. Подумайте и ответьте письменно

1. Кто перезапустил приложение — Deployment, ReplicaSet или kubelet?
   (Подсказка: изменилось ли имя пода? Что такое `restartPolicy`?)
2. Изменился ли IP пода? Почему?

## Что сдать в отчёте

Ответы из шага 3, вывод `kubectl get pods` после краха.
