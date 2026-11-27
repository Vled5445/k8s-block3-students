# Инструкция. Задание 12 — Стратегии обновления и rollback

**Цель:** управлять процессом выкатки и уметь мгновенно откатываться.

---

## Ход работы

### Шаг 1. Настройте стратегию

В `templates/deployment-resources.yaml` добавьте в `spec`
(на одном уровне с `replicas`):

```yaml
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1          # на время выкатки можно 1 под сверху
      maxUnavailable: 0    # неготовых подов — ни одного
```

Поставьте `replicas: 3` и примените.

### Шаг 2. Наблюдайте выкатку

```bash
kubectl get pods -n demo -w &     # наблюдатель во втором терминале
```

Смените `APP_VERSION` на `"4"` и примените. Порядок событий:
появляется 4-й под (surge) → становится Ready → удаляется старый.
Ни в один момент готовых меньше трёх.

### Шаг 3. История и откат

```bash
kubectl rollout history deployment/calc-app -n demo
kubectl rollout undo deployment/calc-app -n demo
kubectl rollout status deployment/calc-app -n demo
```

Проверьте через `/config`, что версия вернулась к `"3"`.

### Шаг 4. А если Recreate?

Измените `strategy.type` на `Recreate` (блок rollingUpdate уберите),
смените версию на `"5"`, примените и наблюдайте: сначала умирают
все старые, потом стартуют новые. При `STARTUP_DELAY` это был бы
заметный простой.

### Шаг 5. Подумайте и ответьте письменно

1. Почему `maxUnavailable: 0` бессмысленен без readiness-пробы?
2. Когда Recreate оправдан, несмотря на простой?
3. Что вернёт `rollout undo`, если откатить дважды подряд?
   Проверьте.

Верните стратегию RollingUpdate.

## Что сдать в отчёте

Вывод rollout history, ответы из шага 5.
