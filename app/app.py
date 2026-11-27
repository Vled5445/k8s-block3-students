"""HTTP-обёртка над калькулятором, v3: эндпоинты для изучения надёжности.

GET /calc?op=add&a=2&b=3   -> {"result": 5}
GET /health                -> liveness-эндпоинт (можно «подвесить» через /hang)
GET /ready                 -> readiness-эндпоинт (200 или 503)
GET /ready/on, /ready/off  -> переключить готовность
GET /hang                  -> /health перестаёт отвечать (имитация зависания)
GET /crash                 -> аварийное завершение процесса
GET /mem?mb=N              -> выделить N МиБ памяти (не освобождается)
GET /cpu?sec=N             -> грузить CPU N секунд
GET /config                -> hostname, pid, задержка старта

Переменные окружения:
  APP_NAME        имя приложения (видно в ответах)
  APP_VERSION     версия конфигурации (видно в /config, для rolling update)
  STARTUP_DELAY   задержка старта в секундах (для темы startupProbe)
"""
import os
import socket
import time

from flask import Flask, jsonify, request

import calculator

STARTUP_DELAY = int(os.getenv("STARTUP_DELAY", "0"))
if STARTUP_DELAY:
    time.sleep(STARTUP_DELAY)  # медленный старт: пробы это заметят

app = Flask(__name__)

APP_NAME = os.getenv("APP_NAME", "calc-app")
APP_VERSION = os.getenv("APP_VERSION", "1")

OPS = {
    "add": calculator.add,
    "sub": calculator.sub,
    "mul": calculator.mul,
    "div": calculator.div,
}

HANG = False        # True -> /health «зависает»
READY = True        # False -> /ready отвечает 503
BALLAST = []        # выделенная память живёт здесь, чтобы GC её не тронул


@app.route("/health")
def health():
    if HANG:
        time.sleep(300)  # процесс жив, но не отвечает
    return jsonify(status="ok")


@app.route("/hang")
def hang():
    global HANG
    HANG = True
    return jsonify(hang=True, note="/health теперь не отвечает")


@app.route("/ready")
def ready():
    if not READY:
        return jsonify(ready=False), 503
    return jsonify(ready=True)


@app.route("/ready/<mode>")
def ready_switch(mode):
    global READY
    READY = mode == "on"
    return jsonify(ready=READY)


@app.route("/crash")
def crash():
    os._exit(1)  # аварийное завершение процесса


@app.route("/mem")
def mem():
    mb = int(request.args.get("mb", "50"))
    BALLAST.append(bytearray(mb * 1024 * 1024))
    return jsonify(allocated_mb=sum(len(b) for b in BALLAST) // (1024 * 1024))


@app.route("/cpu")
def cpu():
    sec = float(request.args.get("sec", "5"))
    t0 = time.time()
    x = 0
    while time.time() - t0 < sec:
        x += 1
    return jsonify(busy_sec=sec, iterations=x)


@app.route("/config")
def config():
    return jsonify(
        app_name=APP_NAME,
        app_version=APP_VERSION,
        hostname=socket.gethostname(),
        pid=os.getpid(),
        startup_delay=STARTUP_DELAY,
    )


@app.route("/calc")
def calc():
    op = request.args.get("op", "add")
    if op not in OPS:
        return jsonify(error=f"unknown op: {op}"), 400
    try:
        a = float(request.args["a"])
        b = float(request.args["b"])
        return jsonify(app=APP_NAME, result=round(OPS[op](a, b), 4))
    except (KeyError, ValueError) as e:
        return jsonify(error=str(e)), 400


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, threaded=True)
