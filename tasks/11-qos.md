# Инструкция. Задание 11 — QoS-классы: кого выселят первым

**Цель:** увидеть три QoS-класса и понять, кого kubelet выселяет
при нехватке ресурсов.

---

## Ход работы

### Шаг 1. Создайте три пода с разными классами

В `templates/qos/` три манифеста: `pod-guaranteed.yaml`
(requests == limits), `pod-burstable.yaml` (requests < limits),
`pod-besteffort.yaml` (ничего не задано). Заполните пропуски
и примените:

```bash
kubectl apply -f templates/qos/
kubectl get pods -n demo
```

### Шаг 2. Проверьте классы

```bash
for p in qos-guaranteed qos-burstable qos-besteffort; do
  echo -n "$p -> "
  kubectl get pod $p -n demo -o jsonpath='{.status.qosClass}'; echo
done
```

### Шаг 3. Подумайте и ответьте письменно

1. Почему под с requests == limits называется Guaranteed — что
   именно гарантируется?
2. На узле кончилась память. В каком порядке kubelet будет
   выселять (evict) эти три пода? Почему?
3. Какой класс вы бы выбрали для: (а) базы данных, (б) веб-фронта,
   (в) разового батча? Обоснуйте.

### Шаг 4. Уберите за собой

```bash
kubectl delete -f templates/qos/
```

## Что сдать в отчёте

Вывод классов по трём подам, ответы из шага 3.
