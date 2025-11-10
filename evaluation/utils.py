import logging
import requests
import os
import csv
import re
import subprocess
import time

from pathlib import Path


def install(pt_chart, dt_chart, dt_values_path, wait):
    result = subprocess.run(
        ["helm", "install", "pt", pt_chart, "--wait"],
        check=True,
        capture_output=True,
        text=True,
    )
    logging.info("[install] installed physical twin")
    logging.debug("[install] output: %s", result.stdout)

    result = subprocess.run(
        [
            "helm",
            "install",
            "dt",
            dt_chart,
            "-f",
            dt_values_path,
            "--wait",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    logging.info("[install] installed digital twin")
    logging.debug("[install] output: %s", result.stdout)

    logging.info("[install] waiting for %s seconds", wait)
    time.sleep(wait)


def set_latency(chaosmesh_path):
    result = subprocess.run(
        ["kubectl", "apply", "-f", chaosmesh_path],
        check=True,
        capture_output=True,
        text=True,
    )
    logging.info("[set_latency] configured latency with %s", chaosmesh_path)
    logging.debug("[set_latency] output: %s", result.stdout)


def monitor_latency(url, duration):
    result = subprocess.run(
        [
            "kubectl",
            "get",
            "pods",
            "--no-headers",
            "-o",
            "custom-columns=:metadata.name",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    mosquitto_pod = [
        line for line in result.stdout.splitlines() if "mosquitto" in line
    ][0]
    logging.info("[monitor_latency] mosquitto pod: %s", mosquitto_pod)
    logging.debug("[monitor_latency] output: %s", result.stdout)
    if not mosquitto_pod:
        raise Exception("[monitor_latency] mosquitto pod not found")

    result = subprocess.run(
        ["kubectl", "get", "pod", mosquitto_pod, "-o", "jsonpath={.status.podIP}"],
        check=True,
        capture_output=True,
        text=True,
    )
    mosquitto_ip = result.stdout
    logging.info("[monitor_latency] mosquitto pod ip: %s", mosquitto_ip)
    logging.debug("[monitor_latency] output: %s", result.stdout)

    body = {"timeout": duration, "host": mosquitto_ip}
    response = requests.post(url, json=body)
    response.raise_for_status()
    logging.info("[monitor_latency] started monitoring latency")

    log_id = response.json()["id"]
    logging.info("[monitor_latency] log id: %s", log_id)
    return log_id


def cleanup(phases_path, wait):
    try:
        result = subprocess.run(
            ["helm", "uninstall", "pt"],
            check=True,
            capture_output=True,
            text=True,
        )
        logging.info("[cleanup] uninstalled physical twin")
        logging.debug("[cleanup] output: %s", result.stdout)
    except subprocess.CalledProcessError as e:
        if "release: not found" in e.stderr:
            logging.info("[cleanup] physical twin not found, nothing to uninstall")
        else:
            logging.error("[cleanup] failed to uninstall physical twin: %s", e.stderr)

    try:
        result = subprocess.run(
            ["helm", "uninstall", "dt"],
            check=True,
            capture_output=True,
            text=True,
        )
        logging.info("[cleanup] uninstalled digital twin")
        logging.debug("[cleanup] output: %s", result.stdout)
    except subprocess.CalledProcessError as e:
        if "release: not found" in e.stderr:
            logging.info("[cleanup] digital twin not found, nothing to uninstall")
        else:
            logging.error("[cleanup] failed to uninstall digital twin: %s", e.stderr)

    logging.info("[cleanup] waiting for %s seconds", wait)
    time.sleep(wait)

    for chaosmesh_path in Path(phases_path).glob("*-chaosmesh.yml"):
        try:
            result = subprocess.run(
                ["kubectl", "delete", "-f", chaosmesh_path],
                check=True,
                capture_output=True,
                text=True,
            )
            logging.info("[cleanup] deleted chaos mesh config: %s", chaosmesh_path)
            logging.debug("[cleanup] output: %s", result.stdout)
        except subprocess.CalledProcessError as e:
            if "NotFound" in e.stderr:
                logging.info(
                    "[cleanup] chaos mesh config (%s) not found, nothing to delete",
                    chaosmesh_path,
                )
            else:
                logging.error(
                    "[cleanup] failed to delete chaos mesh config: %s", e.stderr
                )


def get_metric(address, query, start, end):
    url = address + "/api/v1/query_range"
    params = {
        "query": query,
        "start": start,
        "end": end,
        "step": "1s",
    }
    response = requests.get(url, params=params)
    response.raise_for_status()
    result = response.json()
    logging.debug("%s: %s", query, result)
    return result


def get_data(phase_id, start, end, prometheus_url, log_id, netprobe_url, exp_dir):
    query = 'sum(rate(container_cpu_usage_seconds_total{pod=~"dt-.*", name=~"^k8s_.*"}[1m]))'
    result = get_metric(prometheus_url, query, start, end)
    path = os.path.join(exp_dir, f"{phase_id}-cpu.csv")
    with open(path, "w", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "cpu"])
        for data in result["data"]["result"]:
            for value in data["values"]:
                writer.writerow(value)
    logging.info("[get_data] saved cpu data to %s", path)

    query = 'dt_odte_value{pod=~"dt-.*"}'
    result = get_metric(prometheus_url, query, start, end)
    path = os.path.join(exp_dir, f"{phase_id}-odte.csv")
    with open(path, "w", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "odte"])
        for data in result["data"]["result"]:
            for value in data["values"]:
                writer.writerow(value)
    logging.info("[get_data] saved odte data to %s", path)

    query = 'rate(dt_shadowing_computation_time_msec_sum{app="digital-twin"}[1m]) / rate(dt_shadowing_computation_time_msec_count{app="digital-twin"}[1m])'
    result = get_metric(prometheus_url, query, start, end)
    path = os.path.join(exp_dir, f"{phase_id}-computation.csv")
    with open(path, "w", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "computation"])
        for data in result["data"]["result"]:
            for value in data["values"]:
                writer.writerow(value)
    logging.info("[get_data] saved computation data to %s", path)

    response = requests.get(f"{netprobe_url}/{log_id}")
    response.raise_for_status()
    result = response.json()
    logs = result["logs"]

    pattern = re.compile(r"\[(.*?)\].*?time=([\d.]+) ms")
    results = []
    for log in logs:
        match = pattern.search(log)
        if match:
            timestamp, time = match.groups()
            results.append({"timestamp": timestamp, "latency": float(time)})

    path = os.path.join(exp_dir, f"{phase_id}-latency.csv")
    with open(path, "w", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "latency"])
        for result in results:
            writer.writerow([result["timestamp"], result["latency"]])
    logging.info("[get_data] saved latency data to %s", path)
