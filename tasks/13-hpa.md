# Инструкция. Задание 13 — HPA: масштабирование по нагрузке

**Цель:** пустить нагрузку и посмотреть, как кластер сам добавляет
и убирает поды.

---

## Ход работы

### Шаг 1. Подготовьте Deployment

В `templates/deployment-resources.yaml` должны быть
`requests.cpu: "100m"` и `replicas: 1`. Примените. Проверьте, что
metrics-server отвечает:

```bash
kubectl top pod -n demo
```

### Шаг 2. Создайте HPA

Заполните пропуски в `templates/hpa.yaml` (target 50% CPU,
min 1, max 5) и примените:

```bash
kubectl apply -f templates/hpa.yaml
kubectl get hpa -n demo
```

В колонке TARGETS через минуту появится текущая загрузка, например
`2%/50%`.

### Шаг 3. Нагрузите

В отдельном терминале запустите генератор нагрузки (несколько
параллельных жгучих запросов):

```bash
kubectl port-forward deployment/calc-app 5000:5000 -n demo &
for i in 1 2 3 4; do
  (while true; do curl -s "http://localhost:5000/cpu?sec=5" > /dev/null; done) &
done
kubectl get hpa -n demo -w
```

Через 1–2 минуты utilization перевалит за 50% и HPA начнёт
добавлять поды: 1 → 2 → 4… Дождитесь минимум 3 реплик
(`kubectl get pods -n demo`).

### Шаг 4. Уберите нагрузку

Остановите циклы (`kill %1 %2 ...` или закройте терминал).
Наблюдайте `kubectl get hpa -n demo`: utilization падает сразу,
а вот поды убираются не сразу — стабилизация ~5 минут.

### Шаг 5. Подумайте и ответьте письменно

1. Почему utilization считается от requests.cpu, а не от limits?
2. Почему scale down намеренно медленный? Что было бы без паузы?
3. Кто теперь управляет `spec.replicas` — вы или HPA? Что будет,
   если сделать `kubectl scale deployment/calc-app --replicas=1`
   под нагрузкой?

## Что сдать в отчёте

Вывод `kubectl get hpa` на пике (REPLICAS ≥ 3), ответы из шага 5.
