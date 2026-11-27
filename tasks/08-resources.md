# Инструкция. Задание 8 — Requests и limits: бронируем ресурсы

**Цель:** научиться описывать потребности приложения и видеть,
как это влияет на планирование.

---

## Ход работы

### Шаг 1. Добавьте ресурсы в Deployment

Заполните пропуски в `templates/deployment-resources.yaml`:
появился блок `resources` (requests: cpu 100m / memory 64Mi,
limits: cpu 500m / memory 128Mi). Примените:

```bash
kubectl apply -f templates/deployment-resources.yaml
kubectl rollout status deployment/calc-app -n demo
```

### Шаг 2. Посмотрите, как кластер учёл бронь

```bash
kubectl describe pod -l app=calc-app -n demo | grep -E "QoS Class" -m1
kubectl describe node | grep -A6 "Allocated resources"
kubectl top pod -n demo
```

QoS Class должен быть `Burstable` (requests заданы, но меньше limits).

### Шаг 3. Подумайте и ответьте письменно

1. Что произойдёт, если поставить `requests.cpu: "10"` (10 ядер),
   когда в minikube их 2? Проверьте экспериментально: измените,
   примените, посмотрите `kubectl get pods` и
   `kubectl describe pod | grep -A3 Events`. Верните обратно.
2. Чем requests отличается от limits с точки зрения планировщика?
3. Почему приложение в `kubectl top pod` может показывать меньше,
   чем requests, — и это нормально?

## Что сдать в отчёте

QoS Class, вывод Allocated resources, ответы из шага 3.
