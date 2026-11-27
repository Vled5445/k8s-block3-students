# Инструкция. Задание 0 — проверка окружения

**Цель:** убедиться, что кластер из блоков 1–2 жив, собрать образ v3
и включить metrics-server (понадобится для HPA).

---

## Шаги

```bash
kubectl get nodes                          # minikube Ready
kubectl get pods -A | head                 # системные поды живы
```

Сборка и загрузка образа v3 (из папки блока 3):

```bash
docker build -t calc-app:v3 app/
minikube image load calc-app:v3
minikube addons enable metrics-server      # понадобится в задании 13
kubectl create namespace demo              # если не существует
```

✔ **Контрольная точка:** `minikube image ls | grep calc-app` показывает
`v3`; через 1–2 минуты `kubectl top node` показывает загрузку узла.

## Частые проблемы

| Симптом | Решение |
|---|---|
| кластер остановлен | `minikube start --driver=docker` |
| `kubectl top` → metrics not available | подождать 1–2 минуты, metrics-server ещё стартует |
| образ не собирается | вы в папке блока 3? там должен быть `app/` |
