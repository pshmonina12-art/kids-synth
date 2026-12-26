#!/usr/bin/env python3
"""Локальный конфигуратор детского светового синтезатора.

Отдаёт сайт из ../frontend и прошивает ../firmware через ../arduino-cli.exe.
Заголовки в samples_library не читаются: для выбора звука достаточно имени файла.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import threading
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / "frontend"
FIRMWARE = ROOT / "firmware"
SELECTED = FIRMWARE / "selected_samples.h"
SAMPLES_DIR = FIRMWARE / "samples_library"
CLI = ROOT / "arduino-cli.exe"

# Комментарии в selected_samples.h — в том же виде, что уже лежит в файле.
SAMPLE_COMMENTS = {
    "bell": "колокол",
    "rain": "дождь",
    "laser": "лазер",
    "robot": "робот",
    "organ": "орган",
    "bass": "бас",
    "ufo": "нло",
    "water": "вода",
    "arcade": "аркада",
    "kalimba": "калимба",
    "harp": "арфа",
    "drop": "капля",
    "meow": "котёнок",
    "kick": "бочка",
    "clap": "хлопок",
    "tom": "том-том",
    "bird": "птичка",
    "spring": "пружина",
    "sparkle": "искорки",
    "crickets": "сверчки",
    "purr": "мурлыкание",
    "bubbles": "пузырьки",
    "wind": "ветер",
    "choir": "хор",
    "chimes": "музыка ветра",
    "fire": "костёр",
    "siren": "сирена",
}

FQBN_BY_BOOTLOADER = {
    "old": "arduino:avr:nano:cpu=atmega328old",
    "new": "arduino:avr:nano:cpu=atmega328",
}

INCLUDE_COMMENT_COLUMN = 36
DEFINE_VALUE_COLUMN = 27

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024

# Пока компиляция или загрузка не закончились, повторный /api/upload получает 429.
flash_lock = threading.Lock()
is_flashing = False
flash_cancel = False
flash_process: subprocess.Popen | None = None


class UploadStopped(Exception):
    """Пользователь нажал паузу и прервал compile/upload."""


def configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass


def available_samples() -> set[str]:
    """Имена *.h в библиотеке. Содержимое файлов не читается."""
    names = set()
    if not SAMPLES_DIR.is_dir():
        return names
    for path in SAMPLES_DIR.glob("*.h"):
        if path.is_file() and re.fullmatch(r"[a-z][a-z0-9_]*", path.stem):
            names.add(path.stem)
    return names


def align(prefix: str, value: str, column: int) -> str:
    gap = column - len(prefix)
    if gap < 1:
        gap = 1
    return f"{prefix}{' ' * gap}{value}"


def include_line(slot: int, name: str) -> str:
    label = SAMPLE_COMMENTS.get(name, name)
    prefix = f'#include "samples_library/{name}.h"'
    comment = f"// семпл {slot} — {label}"
    return align(prefix, comment, INCLUDE_COMMENT_COLUMN)


def define_block(slot: int, name: str) -> str:
    upper = name.upper()
    rows = (
        (f"#define SAMPLE{slot}_DATA", f"{upper}_DATA"),
        (f"#define SAMPLE{slot}_NUM_CELLS", f"{upper}_NUM_CELLS"),
        (f"#define SAMPLE{slot}_SAMPLERATE", f"{upper}_SAMPLERATE"),
    )
    return "\n".join(align(prefix, value, DEFINE_VALUE_COLUMN) for prefix, value in rows)


def build_selection_block(slot1: str, slot2: str, slot3: str) -> str:
    names = (slot1, slot2, slot3)
    includes = "\n".join(include_line(index, name) for index, name in enumerate(names, start=1))
    defines = "\n\n".join(define_block(index, name) for index, name in enumerate(names, start=1))
    return f"{includes}\n\n{defines}"


def update_selected_samples(slot1: str, slot2: str, slot3: str) -> None:
    original = SELECTED.read_text(encoding="utf-8")
    block = build_selection_block(slot1, slot2, slot3)
    pattern = re.compile(
        r'#include "samples_library/[A-Za-z0-9_]+\.h".*?'
        r"#define SAMPLE3_SAMPLERATE[ \t]+\w+",
        re.DOTALL,
    )
    updated, count = pattern.subn(lambda _match: block, original, count=1)
    if count != 1:
        raise RuntimeError("В selected_samples.h не найдены три блока семплов")
    if updated == original:
        return
    temporary = SELECTED.with_name("selected_samples.h.tmp")
    temporary.write_text(updated, encoding="utf-8", newline="\n")
    try:
        temporary.replace(SELECTED)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


def decode_output(data: bytes) -> str:
    """arduino-cli пишет UTF-8, а текст Windows-ошибки порта часто приходит в cp1251."""
    if not data:
        return ""
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        pass
    parts = []
    for line in data.splitlines(keepends=True):
        try:
            parts.append(line.decode("utf-8"))
        except UnicodeDecodeError:
            parts.append(line.decode("cp1251", errors="replace"))
    return "".join(parts)


def terminate_process(proc: subprocess.Popen) -> None:
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
            capture_output=True,
        )
        return
    proc.kill()


def run_cli(args: list[str], timeout: int, tracked: bool = False) -> tuple[int, str]:
    global flash_process
    if not CLI.is_file():
        raise FileNotFoundError("Не найден arduino-cli.exe рядом с проектом")
    command = [str(CLI), *args]
    proc = subprocess.Popen(
        command,
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    if tracked:
        with flash_lock:
            if flash_cancel:
                terminate_process(proc)
                try:
                    proc.wait(timeout=5)
                except Exception:
                    pass
                raise UploadStopped()
            flash_process = proc
    try:
        try:
            output, _ = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            terminate_process(proc)
            output, _ = proc.communicate()
            if tracked and flash_cancel:
                raise UploadStopped()
            text = decode_output(output or b"")
            return 1, text + "\nПревышено время ожидания arduino-cli."
        if tracked and flash_cancel:
            raise UploadStopped()
        code = proc.returncode if proc.returncode is not None else 1
        return code, decode_output(output or b"")
    finally:
        if tracked:
            with flash_lock:
                if flash_process is proc:
                    flash_process = None


def trim_log(text: str, limit: int = 20000) -> str:
    if len(text) <= limit:
        return text
    return "...\n" + text[-limit:]


def parse_ports_text(output: str) -> list[dict]:
    found = []
    seen = set()
    for match in re.finditer(r"\b(COM\d+)\b", output, flags=re.IGNORECASE):
        address = match.group(1).upper()
        if address in seen:
            continue
        seen.add(address)
        found.append({"address": address, "label": address})
    return sort_ports(found)


def sort_ports(ports: list[dict]) -> list[dict]:
    def key(item: dict) -> tuple:
        match = re.search(r"(\d+)", item["address"])
        if match:
            return (0, int(match.group(1)), item["address"])
        return (1, 0, item["address"])

    return sorted(ports, key=key)


def parse_ports(output: str) -> list[dict]:
    start = output.find("{")
    end = output.rfind("}")
    if start == -1 or end <= start:
        return parse_ports_text(output)
    try:
        data = json.loads(output[start : end + 1])
    except json.JSONDecodeError:
        return parse_ports_text(output)

    detected = data.get("detected_ports")
    if detected is None:
        detected = data.get("ports") or []
    ports = []
    seen = set()
    for item in detected:
        if not isinstance(item, dict):
            continue
        port = item.get("port") if isinstance(item.get("port"), dict) else item
        address = str(port.get("address") or port.get("label") or "").strip()
        if not address:
            continue
        protocol = str(port.get("protocol") or "")
        if protocol and protocol != "serial":
            continue
        address = address.upper() if address.lower().startswith("com") else address
        if address in seen:
            continue
        seen.add(address)
        label = address
        boards = item.get("matching_boards") or []
        if boards and isinstance(boards, list) and isinstance(boards[0], dict):
            board_name = str(boards[0].get("name") or "").strip()
            if board_name:
                label = f"{address} — {board_name}"
        ports.append({"address": address, "label": label})
    if not ports:
        return parse_ports_text(output)
    return sort_ports(ports)


def collect_ports() -> tuple[list[dict], str]:
    code, output = run_cli(["board", "list", "--format", "json"], timeout=30)
    ports = parse_ports(output)
    if ports or code == 0:
        return ports, output
    _code, plain = run_cli(["board", "list"], timeout=30)
    merged = parse_ports_text(output + "\n" + plain)
    return merged, output + "\n" + plain


def clean_sample(value, field: str, library: set[str]) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Заполни {field}: нужен звук")
    name = value.strip().lower()
    if not re.fullmatch(r"[a-z][a-z0-9_]*", name) or name not in library:
        raise ValueError(f"Неизвестный звук для {field}: {value}")
    return name


def parse_upload(payload) -> dict:
    if not isinstance(payload, dict):
        raise ValueError("Нужен JSON с тремя звуками, портом и загрузчиком")
    library = available_samples()
    slot1 = clean_sample(payload.get("slot1"), "слот «Лево»", library)
    slot2 = clean_sample(payload.get("slot2"), "слот «Центр»", library)
    slot3 = clean_sample(payload.get("slot3"), "слот «Право»", library)
    port_value = payload.get("port")
    if not isinstance(port_value, str) or not port_value.strip():
        raise ValueError("Выбери COM-порт")
    port = port_value.strip().upper()
    if not re.fullmatch(r"COM\d+", port):
        raise ValueError("Порт должен быть вида COM3")
    boot_value = payload.get("bootloader")
    if not isinstance(boot_value, str):
        raise ValueError("Выбери загрузчик: old или new")
    bootloader = boot_value.strip().lower()
    if bootloader not in FQBN_BY_BOOTLOADER:
        raise ValueError("Загрузчик должен быть old или new")
    return {
        "slot1": slot1,
        "slot2": slot2,
        "slot3": slot3,
        "port": port,
        "bootloader": bootloader,
    }


def friendly_failure(stage: str, log: str) -> str:
    low = log.lower()
    missing = (
        "cannot open port",
        "unable to open port",
        "cannot find the file",
        "the system cannot find",
        "не удается найти",
        "не удалось найти",
        "no device found",
        "no such file",
        "device not found",
        "port not found",
    )
    busy = (
        "access is denied",
        "permission denied",
        "port is busy",
        "отказано в доступе",
    )
    if stage == "upload" and any(piece in low for piece in missing):
        return "Плата не найдена. Подключи синтезатор кабелем и выбери правильный COM-порт."
    if stage == "upload" and any(piece in low for piece in busy):
        return "Порт занят. Закрой программу, которая использует этот COM-порт, и попробуй снова."
    if stage == "compile":
        return "Не получилось собрать прошивку. Позови преподавателя и открой подробности."
    return "Не удалось загрузить прошивку. Проверь кабель, COM-порт и тип загрузчика (Old или New)."


def command_log(args: list[str], code: int, output: str) -> str:
    shown = "arduino-cli.exe " + " ".join(args)
    body = output.strip()
    tail = f"\n{body}" if body else ""
    return f"$ {shown}\nкод выхода: {code}{tail}"


def perform_flash(payload: dict):
    port = payload["port"]
    fqbn = FQBN_BY_BOOTLOADER[payload["bootloader"]]
    sketch = str(FIRMWARE)
    print(
        f"Прошивка {port} ({payload['bootloader']}): "
        f"{payload['slot1']}, {payload['slot2']}, {payload['slot3']}",
        flush=True,
    )
    try:
        update_selected_samples(payload["slot1"], payload["slot2"], payload["slot3"])
    except Exception as exc:
        return jsonify(success=False, error=f"Не удалось записать выбранные звуки: {exc}"), 500

    common = ["-p", port, "--fqbn", fqbn, sketch]
    compile_args = ["compile", *common]
    code, compile_out = run_cli(compile_args, timeout=300, tracked=True)
    full_log = "=== compile ===\n" + command_log(compile_args, code, compile_out)
    if code != 0:
        return jsonify(
            success=False,
            error=friendly_failure("compile", compile_out),
            log=trim_log(full_log),
        )

    upload_args = ["upload", *common]
    code, upload_out = run_cli(upload_args, timeout=180, tracked=True)
    full_log += "\n\n=== upload ===\n" + command_log(upload_args, code, upload_out)
    if code != 0:
        return jsonify(
            success=False,
            error=friendly_failure("upload", upload_out),
            log=trim_log(full_log),
        )
    return jsonify(success=True, log=trim_log(full_log))


@app.get("/api/ports")
def api_ports():
    try:
        ports, output = collect_ports()
    except FileNotFoundError as exc:
        return jsonify(success=False, error=str(exc), ports=[]), 500
    except Exception as exc:
        return jsonify(success=False, error=f"Не удалось получить список портов: {exc}", ports=[]), 500
    if not ports and output and "error" in output.lower():
        return jsonify(success=False, error="Не удалось получить список портов", ports=[], log=trim_log(output)), 500
    return jsonify(success=True, ports=ports)


@app.post("/api/upload/pause")
def api_pause_upload():
    global flash_cancel
    with flash_lock:
        if not is_flashing and flash_process is None:
            return jsonify(success=True, paused=False, message="Загрузка сейчас не идёт")
        flash_cancel = True
        proc = flash_process
    if proc is not None and proc.poll() is None:
        terminate_process(proc)
    return jsonify(success=True, paused=True, message="Загрузка остановлена")


@app.post("/api/upload")
def api_upload():
    global is_flashing, flash_cancel
    try:
        payload = parse_upload(request.get_json(silent=True))
    except ValueError as exc:
        return jsonify(success=False, error=str(exc)), 400

    with flash_lock:
        if is_flashing:
            return jsonify(success=False, error="Идет прошивка, подождите"), 429
        is_flashing = True
        flash_cancel = False

    try:
        return perform_flash(payload)
    except UploadStopped:
        return jsonify(success=False, paused=True, error="Загрузка остановлена")
    except FileNotFoundError as exc:
        return jsonify(success=False, error=str(exc)), 500
    except Exception as exc:
        return jsonify(success=False, error=f"Сбой прошивки: {exc}"), 500
    finally:
        with flash_lock:
            is_flashing = False
            flash_cancel = False
            flash_process = None


@app.after_request
def cache_headers(response):
    path = request.path
    if path == "/" or path.endswith((".html", ".css", ".js")):
        response.headers["Cache-Control"] = "no-cache"
    return response


@app.get("/")
def index():
    return send_from_directory(FRONTEND, "index.html")


@app.get("/audio/<filename>")
def audio_file(filename: str):
    if not re.fullmatch(r"[A-Za-z0-9_-]+\.wav", filename):
        return "Не найдено", 404
    response = send_from_directory(FRONTEND / "audio", filename, mimetype="audio/wav")
    response.headers["Cache-Control"] = "no-cache"
    return response


@app.get("/<path:filename>")
def frontend_file(filename: str):
    return send_from_directory(FRONTEND, filename)


@app.errorhandler(404)
def not_found(_error):
    if request.path.startswith("/api/"):
        return jsonify(success=False, error="Не найдено"), 404
    return "Не найдено", 404


def main() -> None:
    configure_stdio()
    print("Световой синтезатор: http://localhost:5000", flush=True)
    app.run(host="127.0.0.1", port=5000, threaded=True, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
