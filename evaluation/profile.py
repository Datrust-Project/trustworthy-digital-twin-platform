import argparse
import json
import logging
import os
import warnings
import uuid
import utils
import time
import statistics

from dotmap import DotMap
from urllib3.exceptions import InsecureRequestWarning
from prometheus_api_client import PrometheusConnect


def main():
    try:
        warnings.simplefilter("ignore", InsecureRequestWarning)
        logging.basicConfig(
            format="%(asctime)s %(levelname)s %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
            level=logging.INFO,
        )
        logger = logging.getLogger()
        for handler in logger.handlers:
            handler.setLevel(logging.INFO)

        parser = argparse.ArgumentParser()
        parser.add_argument("--config", help="path to config file", required=True)
        parser.add_argument("--data", help="path to data directory", required=True)
        parser.add_argument("--pt-chart", help="physical twin chart", required=True)
        parser.add_argument("--dt-chart", help="digital twin chart", required=True)
        args = parser.parse_args()

        config_path = os.path.expanduser(args.config)
        logging.info("config file: %s", config_path)
        with open(config_path) as f:
            config = DotMap(json.load(f))

        id = uuid.uuid4()
        logging.info("generated uuid: %s", str(id))

        data_root_path = os.path.expanduser(args.data)
        data_full_path = os.path.join(data_root_path, str(id))
        os.makedirs(data_full_path)
        logging.info("created directory: %s", data_full_path)

        destination_config_path = os.path.join(data_full_path, "config.json")
        os.system("cp %s %s" % (config_path, destination_config_path))
        logging.info("copied config file to: %s", data_full_path)

        prom = PrometheusConnect(url=config.prometheus_address, disable_ssl=True)

        with open(os.path.join(data_full_path, "cpu.csv"), "w") as f:
            f.write("run,cpu,avg,std\n")

        with open(os.path.join(data_full_path, "proctime.csv"), "w") as f:
            f.write("run,cpu,count,sum,avg\n")

        for i in range(config.runs):
            logging.info("start run: %s", i)

            for cpu in config.cpus:
                logging.info("start cpu: %s", cpu)

                utils.install(
                    args.pt_chart,
                    args.dt_chart,
                    cpu,
                    cpu,
                    config.wait,
                )

                start_time = time.time()

                label = {"app": "digital-twin"}
                start_proctime_sum = float(
                    prom.get_current_metric_value(
                        metric_name="dt_shadowing_computation_time_msec_sum",
                        label_config=label,
                    )[0]["value"][1]
                )
                logging.info("start proctime sum: %s", start_proctime_sum)

                start_proctime_count = float(
                    prom.get_current_metric_value(
                        metric_name="dt_shadowing_computation_time_msec_count",
                        label_config=label,
                    )[0]["value"][1]
                )
                logging.info("start proctime count: %s", start_proctime_count)

                logging.info("waiting for %s seconds", config.duration)
                time.sleep(config.duration)

                end_time = time.time()

                end_proctime_sum = float(
                    prom.get_current_metric_value(
                        metric_name="dt_shadowing_computation_time_msec_sum",
                        label_config=label,
                    )[0]["value"][1]
                )
                logging.info("end proctime sum: %s", end_proctime_sum)

                end_proctime_count = float(
                    prom.get_current_metric_value(
                        metric_name="dt_shadowing_computation_time_msec_count",
                        label_config=label,
                    )[0]["value"][1]
                )
                logging.info("end proctime count: %s", end_proctime_count)

                proctime_sum = end_proctime_sum - start_proctime_sum
                logging.info("total proctime sum: %s", proctime_sum)

                proctime_count = end_proctime_count - start_proctime_count
                logging.info("total proctime count: %s", proctime_count)

                proctime_avg = proctime_sum / proctime_count
                logging.info("proctime avg: %s", proctime_avg)

                with open(os.path.join(data_full_path, "proctime.csv"), "a") as f:
                    f.write(
                        f"{i},{cpu},{proctime_count},{proctime_sum},{proctime_avg}\n"
                    )

                cpu_usage = utils.get_metric(
                    config.prometheus_address,
                    "rate(container_cpu_usage_seconds_total{pod=~'dt-.*', container='digital-twin', name=~'^k8s_.*'}[1m])",
                    start_time,
                    end_time,
                )

                cpu_usage_values = []
                with open(
                    os.path.join(data_full_path, str(i) + "_" + cpu + ".csv"), "w"
                ) as f:
                    f.write("time,value\n")
                    for t in cpu_usage["data"]["result"][0]["values"]:
                        cpu_usage_values.append(float(t[1]))
                        f.write(f"{t[0]},{t[1]}\n")

                logging.info("# cpu usage values: %s", len(cpu_usage_values))
                cpu_usage_values = list(set(cpu_usage_values))
                logging.info("# unique cpu usage values: %s", len(cpu_usage_values))
                cpu_usage_avg = sum(cpu_usage_values) / len(cpu_usage_values)
                cpu_usage_std = statistics.stdev(cpu_usage_values)
                logging.info("cpu usage avg: %s", cpu_usage_avg)
                logging.info("cpu usage std: %s", cpu_usage_std)

                with open(os.path.join(data_full_path, "cpu.csv"), "a") as f:
                    f.write(f"{i},{cpu},{cpu_usage_avg},{cpu_usage_std}\n")

                utils.cleanup(config.wait)
    except Exception as e:
        logging.error(e)


if __name__ == "__main__":
    main()
