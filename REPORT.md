# Блок 3. Надёжность и ресурсы Kubernetes

Выполнил: Подсадный Владислав. Образ `calc-app:v3` собран и загружен в minikube. Эксперименты выполнялись в отдельных пространствах `lab-vlad-3`, `lab-vlad-3-rollout`, `lab-vlad-3-incident`, `lab-vlad-3-final`.

## 1–4. Self-healing и liveness

Без probes аварийный выход основного процесса привёл к перезапуску контейнера: RESTARTS увеличился ([вывод](#file-0)). При `/hang` процесс оставался живым и Pod — Running ([вывод](#file-1)): kubelet не знает, что приложение зависло. С liveness-пробой зависший `/health` вызвал `Liveness probe failed` и `Killing`, контейнер перезапущен ([события](#file-2)). Это занимает время из-за интервала, timeout и допустимого числа неудач. Перезапуск восстанавливает работоспособность после временного сбоя, но не устраняет повторяющийся дефект программы.

Неверная liveness-проверка `/does-not-exist` вернула 404 и сама вызвала перезапуски ([события](#file-3)). Проба должна проверять реальный признак зависания, а не временно недоступную внешнюю зависимость; иначе она может усиливать аварию.

## 5–7. Readiness, обновление, startup

После `/ready/off` один Pod исключён из endpoints, без необходимости перезапускать его; после `/ready/on` готовность возвращена ([до](#file-4), [после](#file-5)). Readiness отключает маршрутизацию к неготовому Pod, liveness перезапускает контейнер. Пример: процесс жив, но не подключился к БД или ещё прогревает кэш. Проверка зависимости от БД может быть уместна в readiness при разумном таймауте; liveness от неё зависит опасно — сбой БД вызовет каскад перезапусков.

Во время rolling update к Service непрерывно направлялись запросы из Pod внутри кластера: в сохранённом цикле 97 ответов `200` ([лог](#file-6)). Это подтверждает доступность в конкретном наблюдаемом интервале, но не гарантирует отсутствие простоев при всех сбоях и нагрузках.

Для медленного запуска использована задержка 30 секунд. Без startupProbe события показывают неудачную liveness и перезапуск, с startupProbe приложение дождалось старта ([события](#file-7), [состояние](#file-8)). StartupProbe даёт ограниченный бюджет времени при старте, затем проверки продолжают liveness и readiness. Большой `initialDelaySeconds` тоже даёт время на старт, но каждый новый контейнер будет так долго ждать первого обнаружения зависания. Начальные параметры для production выбираются по замерам реального холодного старта с запасом.

## 8–11. Ресурсы

На узле доступно 8 CPU. Pod с запросом 10 CPU остался Pending: планировщик сообщил `Insufficient cpu` ([события](#file-10), [ресурсы узла](#file-9)). Requests учитываются при размещении, limits ограничивают потребление. Фактическое использование может быть ниже requests, потому что приложение не обязано постоянно потреблять весь запрошенный объём.

В Deployment заданы requests CPU 100m / memory 64Mi и limits CPU 500m / memory 256Mi; это QoS Burstable. Requests учитываются при планировании и являются базой для CPU utilization HPA; limits ограничивают потребление. При memory limit 64Mi запрос выделения 100MiB завершил контейнер с `OOMKilled`, код 137 ([вывод](#file-11)): память ограничивает механизм cgroups/ядро. Лимит выбирают по измерениям использования и пикам с запасом.

При CPU 500m запрос занял 5,1 с и выполнил 28 854 885 итераций; при 100m — 5,5 с и 4 128 324 итерации ([вывод](#file-12)). Важно: `/cpu?sec=5` работает по **настенным часам**, поэтому утверждение задания, что он обязательно будет выполняться намного дольше, неверно. Он выполняет меньше итераций за то же время. Для сравнения времени фиксированного объёма работы нужен другой тест. CPU ограничивается планировщиком, а не OOM-убийством; метрики throttling и задержек помогают отличить лимит от проблемы кода. Применимость CPU limits зависит от сервиса и требований к изоляции.

Проверенные классы: BestEffort, Burstable и Guaranteed ([вывод](#file-13)). При давлении на ресурсы приоритет выселения зависит не только от QoS, но также от превышения requests, приоритета Pod и потребления; упрощённо первыми уязвимы BestEffort.

## 12–13. Rolling update, rollback и HPA

При смене `APP_VERSION` с 3 на 4 и `rollout undo` вернулась версия 3 ([история](#file-16), [ответ](#file-15)). Без readiness `maxUnavailable: 0` не гарантирует, что приложение готово принимать запросы. Recreate применим, например, когда две версии не могут одновременно работать с общей схемой или ресурсом, но допускает простой. Повторный `undo` использует предыдущую ревизию; стратегия Recreate и два последовательных отката также проверены: после откатов приложение вернулось к версии 6 ([состояние и история](#file-14)).

При нагрузке HPA показал 239% от requests при цели 50% и увеличил число реплик до четырёх ([вывод](#file-17)). CPU utilization рассчитывается относительно requests; без него метрика неприменима. Замедленный scale-down уменьшает колебания числа реплик. Когда HPA активен, контроллер корректирует число реплик и может перезаписать ручной `scale`.

## 14–15. Инцидент и итоговый стенд

| Признак | Причина | Исправление |
|---|---|---|
| готовность не проходит, нет endpoints | readiness обращается на 8080 вместо 5000 | порт 5000 |
| перезапуски, liveness возвращает 404 | путь `/healthz`, которого нет | `/health` |
| чрезмерный requests CPU 1500m на реплику | плохо помещается в ограниченный кластер | 100m для учебного стенда |

Проверялись Service/endpoints → Pod и условия планирования → события и пробы → логи. На этой машине Pod с 1500m всё же был запланирован, поэтому фактическую ошибку `Insufficient cpu` не наблюдал; оба сбоя проб подтверждены событиями ([до](#file-18), [после](#file-19)). После исправления в течение двух минут выполнялись запросы к приложению: все 59 ответов имели код 200 ([вывод](#file-21)).

Финальный стенд создан с двумя репликами, startup/liveness/readiness, requests 100m/64Mi, limits 500m/128Mi, Service и HPA 2–4 при цели 50% ([манифест](#file-27), [статус](#file-24), [HPA](#file-22), [перезапуск](#file-23)).


---

## Приложение: манифесты и выводы команд

<a id="file-0"></a>

### evidence/01-crash.txt

```
NAME        READY   STATUS    RESTARTS     AGE   IP            NODE       NOMINATED NODE   READINESS GATES
no-probes   1/1     Running   1 (2s ago)   3s    10.244.0.61   minikube   <none>           <none>

```

<a id="file-1"></a>

### evidence/02-hang.txt

```
{"hang":true,"note":"/health \u0442\u0435\u043f\u0435\u0440\u044c \u043d\u0435 \u043e\u0442\u0432\u0435\u0447\u0430\u0435\u0442"}

NAME        READY   STATUS    RESTARTS   AGE   IP            NODE       NOMINATED NODE   READINESS GATES
no-probes   1/1     Running   0          1s    10.244.0.61   minikube   <none>           <none>

```

<a id="file-2"></a>

### evidence/03-liveness.txt

```
  Ready                       False 
  ContainersReady             False 
  PodScheduled                True 
Volumes:
  kube-api-access-jgh9p:
    Type:                    Projected (a volume that contains injected data from multiple sources)
    TokenExpirationSeconds:  3607
    ConfigMapName:           kube-root-ca.crt
    Optional:                false
    DownwardAPI:             true
QoS Class:                   Burstable
Node-Selectors:              <none>
Tolerations:                 node.kubernetes.io/not-ready:NoExecute op=Exists for 300s
                             node.kubernetes.io/unreachable:NoExecute op=Exists for 300s
Events:
  Type     Reason     Age                From               Message
  ----     ------     ----               ----               -------
  Normal   Scheduled  87s                default-scheduler  Successfully assigned lab-vlad-3/calc-app-668c95578d-m2vh4 to minikube
  Warning  Unhealthy  60s (x4 over 66s)  kubelet            Readiness probe failed: HTTP probe failed with statuscode: 503
  Warning  Unhealthy  31s (x3 over 41s)  kubelet            Liveness probe failed: Get "http://10.244.0.23:5000/health": context deadline exceeded (Client.Timeout exceeded while awaiting headers)
  Normal   Killing    31s                kubelet            Container calc-app failed liveness probe, will be restarted
  Normal   Pulled     1s (x2 over 87s)   kubelet            Container image "calc-app:v3" already present on machine and can be accessed by the pod
  Normal   Created    1s (x2 over 87s)   kubelet            Container created
  Normal   Started    1s (x2 over 87s)   kubelet            Container started
  Warning  Unhealthy  1s (x3 over 87s)   kubelet            Readiness probe failed: Get "http://10.244.0.23:5000/ready": dial tcp 10.244.0.23:5000: connect: connection refused

```

<a id="file-3"></a>

### evidence/04-liveness-trap.txt

```
Volumes:
  kube-api-access-5m4d4:
    Type:                    Projected (a volume that contains injected data from multiple sources)
    TokenExpirationSeconds:  3607
    ConfigMapName:           kube-root-ca.crt
    Optional:                false
    DownwardAPI:             true
QoS Class:                   BestEffort
Node-Selectors:              <none>
Tolerations:                 node.kubernetes.io/not-ready:NoExecute op=Exists for 300s
                             node.kubernetes.io/unreachable:NoExecute op=Exists for 300s
Events:
  Type     Reason     Age                From               Message
  ----     ------     ----               ----               -------
  Normal   Scheduled  42s                default-scheduler  Successfully assigned lab-vlad-3/liveness-trap to minikube
  Warning  Unhealthy  31s (x2 over 36s)  kubelet            Liveness probe failed: HTTP probe failed with statuscode: 404
  Normal   Killing    31s                kubelet            Container calc failed liveness probe, will be restarted
  Normal   Pulled     1s (x2 over 41s)   kubelet            Container image "calc-app:v3" already present on machine and can be accessed by the pod
  Normal   Created    1s (x2 over 41s)   kubelet            Container created
  Normal   Started    1s (x2 over 41s)   kubelet            Container started

```

<a id="file-4"></a>

### evidence/05-ready-before.txt

```
NAME           ENDPOINTS                           AGE
calc-service   10.244.0.22:5000,10.244.0.23:5000   21s

```

<a id="file-5"></a>

### evidence/05-ready-off.txt

```
NAME           ENDPOINTS          AGE
calc-service   10.244.0.22:5000   27s

```

<a id="file-6"></a>

### evidence/06-rollout-requests.txt

```
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200

```

<a id="file-7"></a>

### evidence/07-startup-events.txt

```
    Type:                    Projected (a volume that contains injected data from multiple sources)
    TokenExpirationSeconds:  3607
    ConfigMapName:           kube-root-ca.crt
    Optional:                false
    DownwardAPI:             true
QoS Class:                   BestEffort
Node-Selectors:              <none>
Tolerations:                 node.kubernetes.io/not-ready:NoExecute op=Exists for 300s
                             node.kubernetes.io/unreachable:NoExecute op=Exists for 300s
Events:
  Type     Reason     Age                From               Message
  ----     ------     ----               ----               -------
  Normal   Scheduled  33s                default-scheduler  Successfully assigned lab-vlad-3/startup-bad to minikube
  Normal   Pulled     33s                kubelet            Container image "calc-app:v3" already present on machine and can be accessed by the pod
  Normal   Created    33s                kubelet            Container created
  Normal   Started    33s                kubelet            Container started
  Warning  Unhealthy  24s (x3 over 30s)  kubelet            Liveness probe failed: Get "http://10.244.0.60:5000/health": dial tcp 10.244.0.60:5000: connect: connection refused
  Normal   Killing    24s                kubelet            Container calc failed liveness probe, will be restarted

```

<a id="file-8"></a>

### evidence/07-startup.txt

```
NAME           READY   STATUS    RESTARTS   AGE   IP            NODE       NOMINATED NODE   READINESS GATES
startup-bad    1/1     Running   0          34s   10.244.0.60   minikube   <none>           <none>
startup-good   1/1     Running   0          33s   10.244.0.59   minikube   <none>           <none>

```

<a id="file-9"></a>

### evidence/08-allocated.txt

```
Allocated resources:
  (Total limits may be over 100 percent, i.e., overcommitted.)
  Resource           Requests      Limits
  --------           --------      ------
  cpu                2150m (26%)   10 (125%)
  memory             1278Mi (21%)  2204Mi (37%)
  ephemeral-storage  0 (0%)        0 (0%)
  hugepages-1Gi      0 (0%)        0 (0%)

```

<a id="file-10"></a>

### evidence/08-insufficient-cpu.txt

```
Name:             requests-test-vlad
Namespace:        lab-vlad-3
Priority:         0
Service Account:  default
Node:             <none>
Labels:           run=requests-test-vlad
Annotations:      <none>
Status:           Pending
IP:               
IPs:              <none>
Containers:
  calc:
    Image:      calc-app:v3
    Port:       <none>
    Host Port:  <none>
    Requests:
      cpu:        10
      memory:     64Mi
    Environment:  <none>
    Mounts:
      /var/run/secrets/kubernetes.io/serviceaccount from kube-api-access-477cz (ro)
Conditions:
  Type           Status
  PodScheduled   False 
Volumes:
  kube-api-access-477cz:
    Type:                    Projected (a volume that contains injected data from multiple sources)
    TokenExpirationSeconds:  3607
    ConfigMapName:           kube-root-ca.crt
    Optional:                false
    DownwardAPI:             true
QoS Class:                   Burstable
Node-Selectors:              <none>
Tolerations:                 node.kubernetes.io/not-ready:NoExecute op=Exists for 300s
                             node.kubernetes.io/unreachable:NoExecute op=Exists for 300s
Events:
  Type     Reason            Age   From               Message
  ----     ------            ----  ----               -------
  Warning  FailedScheduling  57s   default-scheduler  0/1 nodes are available: 1 Insufficient cpu. preemption: 0/1 nodes are available: 1 Preemption is not helpful for scheduling.

```

<a id="file-11"></a>

### evidence/09-oom.txt

```
{"terminated":{"containerID":"containerd://0d3efcd500070ee497efdacf20e1d3a99280c22752d37be34e3d7d7af7a74378","exitCode":137,"finishedAt":"2026-12-02T19:28:21Z","reason":"OOMKilled","startedAt":"2026-12-02T19:28:09Z"}}
```

<a id="file-12"></a>

### evidence/10-cpu.txt

```
cpu-500
{"busy_sec":5.0,"iterations":28854885}

elapsed 5.1
cpu-100
{"busy_sec":5.0,"iterations":4128324}

elapsed 5.5

```

<a id="file-13"></a>

### evidence/11-qos.txt

```
NAME                        QOS
calc-app-668c95578d-m2vh4   Burstable
calc-app-668c95578d-wb7n2   Burstable
qos-best-effort             BestEffort
qos-burstable               Burstable
qos-guaranteed              Guaranteed

```

<a id="file-14"></a>

### evidence/12-recreate-history.txt

```
deployment.apps/calc-app 
REVISION  CHANGE-CAUSE
1         <none>
3         <none>
4         <none>
7         <none>
8         <none>

apiVersion: apps/v1
kind: Deployment
metadata:
  annotations:
    deployment.kubernetes.io/revision: "8"
    kubectl.kubernetes.io/last-applied-configuration: |
      {"apiVersion":"apps/v1","kind":"Deployment","metadata":{"annotations":{},"name":"calc-app","namespace":"lab-vlad-3-rollout"},"spec":{"replicas":2,"selector":{"matchLabels":{"app":"calc-app"}},"template":{"metadata":{"labels":{"app":"calc-app"}},"spec":{"containers":[{"image":"calc-app:v3","imagePullPolicy":"Never","livenessProbe":{"failureThreshold":3,"httpGet":{"path":"/health","port":5000},"initialDelaySeconds":5,"periodSeconds":5,"timeoutSeconds":1},"name":"calc-app","ports":[{"containerPort":5000}],"readinessProbe":{"httpGet":{"path":"/ready","port":5000},"periodSeconds":3,"timeoutSeconds":1},"resources":{"limits":{"cpu":"500m","memory":"256Mi"},"requests":{"cpu":"100m","memory":"64Mi"}}}]}}}}
  creationTimestamp: "2026-12-02T19:36:27Z"
  generation: 9
  name: calc-app
  namespace: lab-vlad-3-rollout
  resourceVersion: "44627"
  uid: 5ac66bfb-2307-44fd-b5fd-f74cc48a03d8
spec:
  progressDeadlineSeconds: 600
  replicas: 2
  revisionHistoryLimit: 10
  selector:
    matchLabels:
      app: calc-app
  strategy:
    type: Recreate
  template:
    metadata:
      labels:
        app: calc-app
    spec:
      containers:
      - env:
        - name: APP_VERSION
          value: "6"
        image: calc-app:v3
        imagePullPolicy: Never
        livenessProbe:
          failureThreshold: 3
          httpGet:
            path: /health
            port: 5000
            scheme: HTTP
          initialDelaySeconds: 5
          periodSeconds: 5
          successThreshold: 1
          timeoutSeconds: 1
        name: calc-app
        ports:
        - containerPort: 5000
          protocol: TCP
        readinessProbe:
          failureThreshold: 3
          httpGet:
            path: /ready
            port: 5000
            scheme: HTTP
          periodSeconds: 3
          successThreshold: 1
          timeoutSeconds: 1
        resources:
          limits:
            cpu: 500m
            memory: 256Mi
          requests:
            cpu: 100m
            memory: 64Mi
        terminationMessagePath: /dev/termination-log
        terminationMessagePolicy: File
      dnsPolicy: ClusterFirst
      restartPolicy: Always
      schedulerName: default-scheduler
      securityContext: {}
      terminationGracePeriodSeconds: 30
status:
  availableReplicas: 2
  conditions:
  - lastTransitionTime: "2026-12-02T19:36:27Z"
    lastUpdateTime: "2026-12-05T07:21:52Z"
    message: ReplicaSet "calc-app-5b8ff667d4" has successfully progressed.
    reason: NewReplicaSetAvailable
    status: "True"
    type: Progressing
  - lastTransitionTime: "2026-12-05T07:23:07Z"
    lastUpdateTime: "2026-12-05T07:23:07Z"
    message: Deployment has minimum availability.
    reason: MinimumReplicasAvailable
    status: "True"
    type: Available
  observedGeneration: 9
  readyReplicas: 2
  replicas: 2
  terminatingReplicas: 0
  updatedReplicas: 2

```

<a id="file-15"></a>

### evidence/12-rollback.txt

```
{"app_name":"calc-app","app_version":"3","hostname":"calc-app-f9cdd7677-2c6v8","pid":1,"startup_delay":0}


```

<a id="file-16"></a>

### evidence/12-rollout-history.txt

```
deployment.apps/calc-app 
REVISION  CHANGE-CAUSE
1         <none>
2         <none>
3         <none>


```

<a id="file-17"></a>

### evidence/13-hpa.txt

```
NAME       REFERENCE             TARGETS         MINPODS   MAXPODS   REPLICAS   AGE
calc-hpa   Deployment/calc-app   cpu: 239%/50%   1         5         4          106s

```

<a id="file-18"></a>

### evidence/14-events-before.txt

```
  Warning  Unhealthy  3s (x2 over 8s)   kubelet            Liveness probe failed: HTTP probe failed with statuscode: 404
  Warning  Unhealthy  2s (x4 over 12s)  kubelet            Readiness probe failed: Get "http://10.244.0.54:8080/ready": dial tcp 10.244.0.54:8080: connect: connection refused
  Warning  Unhealthy  3s (x2 over 8s)   kubelet            Liveness probe failed: HTTP probe failed with statuscode: 404
  Warning  Unhealthy  2s (x4 over 12s)  kubelet            Readiness probe failed: Get "http://10.244.0.53:8080/ready": dial tcp 10.244.0.53:8080: connect: connection refused
  Warning  Unhealthy  3s (x2 over 8s)   kubelet            Liveness probe failed: HTTP probe failed with statuscode: 404
  Warning  Unhealthy  2s (x4 over 12s)  kubelet            Readiness probe failed: Get "http://10.244.0.55:8080/ready": dial tcp 10.244.0.55:8080: connect: connection refused

```

<a id="file-19"></a>

### evidence/14-incident-after.txt

```
NAME                            READY   STATUS        RESTARTS   AGE   IP            NODE       NOMINATED NODE   READINESS GATES
pod/calc-app-5c5645f8c8-bk2bx   1/1     Running       0          6s    10.244.0.58   minikube   <none>           <none>
pod/calc-app-5c5645f8c8-nxrcw   1/1     Running       0          12s   10.244.0.57   minikube   <none>           <none>
pod/calc-app-5c5645f8c8-wkxx5   1/1     Running       0          19s   10.244.0.56   minikube   <none>           <none>
pod/calc-app-8994d5759-bxfzp    0/1     Terminating   0          33s   10.244.0.54   minikube   <none>           <none>
pod/calc-app-8994d5759-dwhcx    0/1     Terminating   0          33s   10.244.0.53   minikube   <none>           <none>
pod/calc-app-8994d5759-tcst7    0/1     Terminating   0          33s   10.244.0.55   minikube   <none>           <none>

NAME                     ENDPOINTS                                            AGE
endpoints/calc-service   10.244.0.56:5000,10.244.0.57:5000,10.244.0.58:5000   33s

```

<a id="file-20"></a>

### evidence/14-incident-before.txt

```
NAME                       READY   STATUS    RESTARTS   AGE   IP       NODE       NOMINATED NODE   READINESS GATES
calc-app-8994d5759-bxfzp   0/1     Pending   0          0s    <none>   minikube   <none>           <none>
calc-app-8994d5759-dwhcx   0/1     Pending   0          0s    <none>   minikube   <none>           <none>
calc-app-8994d5759-tcst7   0/1     Pending   0          0s    <none>   minikube   <none>           <none>

```

<a id="file-21"></a>

### evidence/14-stability.txt

```
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200
200

```

<a id="file-22"></a>

### evidence/15-final-hpa.txt

```
NAME       REFERENCE             TARGETS        MINPODS   MAXPODS   REPLICAS   AGE
calc-hpa   Deployment/calc-app   cpu: 28%/50%   2         4         2          2d11h

```

<a id="file-23"></a>

### evidence/15-final-restart.txt

```
NAME                        READY   STATUS    RESTARTS     AGE   IP            NODE       NOMINATED NODE   READINESS GATES
calc-app-5f76ff8747-ccrcg   1/1     Running   1 (2s ago)   64s   10.244.0.77   minikube   <none>           <none>

```

<a id="file-24"></a>

### evidence/15-final.txt

```
NAME                            READY   STATUS    RESTARTS   AGE
pod/calc-app-5f76ff8747-ccrcg   1/1     Running   0          6s
pod/calc-app-5f76ff8747-rjxj2   1/1     Running   0          6s

NAME                                           REFERENCE             TARGETS              MINPODS   MAXPODS   REPLICAS   AGE
horizontalpodautoscaler.autoscaling/calc-hpa   Deployment/calc-app   cpu: <unknown>/50%   2         4         2          6s

```

<a id="file-25"></a>

### solution/cpu-test.yaml

```
apiVersion: v1
kind: Pod
metadata: {name: cpu-100, namespace: lab-vlad-3}
spec:
  containers:
  - name: calc
    image: calc-app:v3
    imagePullPolicy: Never
    resources: {requests: {cpu: 50m, memory: 32Mi}, limits: {cpu: 100m, memory: 128Mi}}
---
apiVersion: v1
kind: Pod
metadata: {name: cpu-500, namespace: lab-vlad-3}
spec:
  containers:
  - name: calc
    image: calc-app:v3
    imagePullPolicy: Never
    resources: {requests: {cpu: 50m, memory: 32Mi}, limits: {cpu: 500m, memory: 128Mi}}

```

<a id="file-26"></a>

### solution/deployment.yaml

```
apiVersion: apps/v1
kind: Deployment
metadata: {name: calc-app, namespace: lab-vlad-3}
spec:
  replicas: 2
  selector: {matchLabels: {app: calc-app}}
  template:
    metadata: {labels: {app: calc-app}}
    spec:
      containers:
      - name: calc-app
        image: calc-app:v3
        imagePullPolicy: Never
        ports: [{containerPort: 5000}]
        resources:
          requests: {cpu: 100m, memory: 64Mi}
          limits: {cpu: 500m, memory: 256Mi}
        livenessProbe:
          httpGet: {path: /health, port: 5000}
          initialDelaySeconds: 5
          periodSeconds: 5
          timeoutSeconds: 1
          failureThreshold: 3
        readinessProbe:
          httpGet: {path: /ready, port: 5000}
          periodSeconds: 3
          timeoutSeconds: 1

```

<a id="file-27"></a>

### solution/final.yaml

```
apiVersion: v1
kind: Namespace
metadata: {name: lab-vlad-3-final}
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: calc-app, namespace: lab-vlad-3-final}
spec:
  replicas: 2
  strategy: {type: RollingUpdate, rollingUpdate: {maxSurge: 1, maxUnavailable: 0}}
  selector: {matchLabels: {app: calc-app}}
  template:
    metadata: {labels: {app: calc-app}}
    spec:
      containers:
      - name: calc-app
        image: calc-app:v3
        imagePullPolicy: Never
        ports: [{containerPort: 5000}]
        resources:
          requests: {cpu: 100m, memory: 64Mi}
          limits: {cpu: 500m, memory: 128Mi}
        startupProbe: {httpGet: {path: /health, port: 5000}, periodSeconds: 5, failureThreshold: 18}
        livenessProbe: {httpGet: {path: /health, port: 5000}, periodSeconds: 5, timeoutSeconds: 1, failureThreshold: 3}
        readinessProbe: {httpGet: {path: /ready, port: 5000}, periodSeconds: 3}
---
apiVersion: v1
kind: Service
metadata: {name: calc-service, namespace: lab-vlad-3-final}
spec:
  selector: {app: calc-app}
  ports: [{port: 80, targetPort: 5000}]
---
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata: {name: calc-hpa, namespace: lab-vlad-3-final}
spec:
  scaleTargetRef: {apiVersion: apps/v1, kind: Deployment, name: calc-app}
  minReplicas: 2
  maxReplicas: 4
  metrics:
  - type: Resource
    resource:
      name: cpu
      target: {type: Utilization, averageUtilization: 50}

```

<a id="file-28"></a>

### solution/hpa.yaml

```
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata: {name: calc-hpa, namespace: lab-vlad-3}
spec:
  scaleTargetRef: {apiVersion: apps/v1, kind: Deployment, name: calc-app}
  minReplicas: 1
  maxReplicas: 5
  metrics:
  - type: Resource
    resource:
      name: cpu
      target: {type: Utilization, averageUtilization: 50}

```

<a id="file-29"></a>

### solution/incident/01-service.yaml

```
# Инцидент, часть 1 из 2. Service (этот манифест исправен).

apiVersion: v1
kind: Service

metadata:
  name: calc-service
  namespace: lab-vlad-3-incident

spec:
  type: ClusterIP
  selector:
    app: calc-app
  ports:
    - port: 80
      targetPort: 5000

```

<a id="file-30"></a>

### solution/incident/02-deployment.yaml

```
# Инцидент, часть 2 из 2. Deployment.
# В этом файле ТРИ независимые поломки. Не читайте файл до того,
# как продиагностируете симптомы через kubectl!

apiVersion: apps/v1
kind: Deployment

metadata:
  name: calc-app
  namespace: lab-vlad-3-incident

spec:
  replicas: 3
  selector:
    matchLabels:
      app: calc-app
  template:
    metadata:
      labels:
        app: calc-app
    spec:
      containers:
        - name: calc-app
          image: calc-app:v3
          imagePullPolicy: Never
          ports:
            - containerPort: 5000
          env:
            - name: APP_VERSION
              value: "1"

          resources:
            requests:
              cpu: "1500m"
              memory: "64Mi"
            limits:
              cpu: "2"
              memory: "128Mi"

          readinessProbe:
            httpGet:
              path: /ready
              port: 8080
            periodSeconds: 5

          livenessProbe:
            httpGet:
              path: /healthz
              port: 5000
            periodSeconds: 5
            timeoutSeconds: 2
            failureThreshold: 3

```

<a id="file-31"></a>

### solution/incident-fixed.yaml

```
# Инцидент, часть 2 из 2. Deployment.
# В этом файле ТРИ независимые поломки. Не читайте файл до того,
# как продиагностируете симптомы через kubectl!

apiVersion: apps/v1
kind: Deployment

metadata:
  name: calc-app
  namespace: lab-vlad-3-incident

spec:
  replicas: 3
  selector:
    matchLabels:
      app: calc-app
  template:
    metadata:
      labels:
        app: calc-app
    spec:
      containers:
        - name: calc-app
          image: calc-app:v3
          imagePullPolicy: Never
          ports:
            - containerPort: 5000
          env:
            - name: APP_VERSION
              value: "1"

          resources:
            requests:
              cpu: "100m"
              memory: "64Mi"
            limits:
              cpu: "2"
              memory: "128Mi"

          readinessProbe:
            httpGet:
              path: /ready
              port: 5000
            periodSeconds: 5

          livenessProbe:
            httpGet:
              path: /health
              port: 5000
            periodSeconds: 5
            timeoutSeconds: 2
            failureThreshold: 3

```

<a id="file-32"></a>

### solution/liveness-trap.yaml

```
apiVersion: v1
kind: Pod
metadata: {name: liveness-trap, namespace: lab-vlad-3}
spec:
  containers:
  - name: calc
    image: calc-app:v3
    imagePullPolicy: Never
    livenessProbe:
      httpGet: {path: /does-not-exist, port: 5000}
      periodSeconds: 5
      failureThreshold: 2

```

<a id="file-33"></a>

### solution/no-probes.yaml

```
apiVersion: v1
kind: Pod
metadata: {name: no-probes, namespace: lab-vlad-3}
spec:
  containers:
  - name: calc
    image: calc-app:v3
    imagePullPolicy: Never

```

<a id="file-34"></a>

### solution/oom.yaml

```
apiVersion: v1
kind: Pod
metadata: {name: oom-test, namespace: lab-vlad-3}
spec:
  containers:
  - name: calc
    image: calc-app:v3
    imagePullPolicy: Never
    resources:
      requests: {memory: 32Mi, cpu: 50m}
      limits: {memory: 64Mi, cpu: 500m}

```

<a id="file-35"></a>

### solution/qos.yaml

```
apiVersion: v1
kind: Pod
metadata: {name: qos-best-effort, namespace: lab-vlad-3}
spec:
  containers: [{name: calc, image: 'calc-app:v3', imagePullPolicy: Never}]
---
apiVersion: v1
kind: Pod
metadata: {name: qos-burstable, namespace: lab-vlad-3}
spec:
  containers:
  - name: calc
    image: calc-app:v3
    imagePullPolicy: Never
    resources:
      requests: {cpu: 50m, memory: 32Mi}
      limits: {cpu: 200m, memory: 128Mi}
---
apiVersion: v1
kind: Pod
metadata: {name: qos-guaranteed, namespace: lab-vlad-3}
spec:
  containers:
  - name: calc
    image: calc-app:v3
    imagePullPolicy: Never
    resources:
      requests: {cpu: 100m, memory: 128Mi}
      limits: {cpu: 100m, memory: 128Mi}

```

<a id="file-36"></a>

### solution/rollout-service.yaml

```
apiVersion: v1
kind: Service
metadata: {name: calc-service, namespace: lab-vlad-3-rollout}
spec:
  selector: {app: calc-app}
  ports: [{port: 80, targetPort: 5000}]

```

<a id="file-37"></a>

### solution/rollout.yaml

```
apiVersion: apps/v1
kind: Deployment
metadata: {name: calc-app, namespace: lab-vlad-3-rollout}
spec:
  replicas: 2
  selector: {matchLabels: {app: calc-app}}
  template:
    metadata: {labels: {app: calc-app}}
    spec:
      containers:
      - name: calc-app
        image: calc-app:v3
        imagePullPolicy: Never
        ports: [{containerPort: 5000}]
        resources:
          requests: {cpu: 100m, memory: 64Mi}
          limits: {cpu: 500m, memory: 256Mi}
        livenessProbe:
          httpGet: {path: /health, port: 5000}
          initialDelaySeconds: 5
          periodSeconds: 5
          timeoutSeconds: 1
          failureThreshold: 3
        readinessProbe:
          httpGet: {path: /ready, port: 5000}
          periodSeconds: 3
          timeoutSeconds: 1

```

<a id="file-38"></a>

### solution/service.yaml

```
apiVersion: v1
kind: Service
metadata: {name: calc-service, namespace: lab-vlad-3}
spec:
  selector: {app: calc-app}
  ports: [{port: 80, targetPort: 5000}]

```

<a id="file-39"></a>

### solution/startup.yaml

```
apiVersion: v1
kind: Pod
metadata: {name: startup-bad, namespace: lab-vlad-3}
spec:
  containers:
  - name: calc
    image: calc-app:v3
    imagePullPolicy: Never
    env: [{name: STARTUP_DELAY, value: "30"}]
    livenessProbe:
      httpGet: {path: /health, port: 5000}
      initialDelaySeconds: 2
      periodSeconds: 3
      timeoutSeconds: 1
      failureThreshold: 3
---
apiVersion: v1
kind: Pod
metadata: {name: startup-good, namespace: lab-vlad-3}
spec:
  containers:
  - name: calc
    image: calc-app:v3
    imagePullPolicy: Never
    env: [{name: STARTUP_DELAY, value: "30"}]
    startupProbe:
      httpGet: {path: /health, port: 5000}
      periodSeconds: 3
      failureThreshold: 20
    livenessProbe:
      httpGet: {path: /health, port: 5000}
      periodSeconds: 5
      failureThreshold: 3
    readinessProbe:
      httpGet: {path: /ready, port: 5000}
      periodSeconds: 3

```

