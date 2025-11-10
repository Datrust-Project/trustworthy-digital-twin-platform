import argparse
import json
import logging
import os
import uuid
import warnings
import time
import utils

from dotmap import DotMap
from urllib3.exceptions import InsecureRequestWarning


def run(phase):
    chaosmesh_path = os.path.join(phase.path, f"phase-{phase.id}-chaosmesh.yml")
    utils.set_latency(chaosmesh_path)

    dt_values_path = os.path.join(phase.path, f"phase-{phase.id}-helm.yml")
    utils.install(phase.pt_chart, phase.dt_chart, dt_values_path, phase.wait)

    log_id = utils.monitor_latency(phase.startping_url, phase.duration)

    start = time.time()
    logging.info("[run] start time: %s", start)

    logging.info("[run] waiting for %s seconds", phase.duration)
    time.sleep(phase.duration)

    end = time.time()
    logging.info("[run] end time: %s", end)

    utils.get_data(
        phase.id,
        start,
        end,
        phase.prometheus_url,
        log_id,
        phase.getlog_url,
        phase.data_path,
    )

    utils.cleanup(phase.path, phase.wait)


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
        parser.add_argument("--phases", help="path to phases directory", required=True)
        parser.add_argument("--data", help="path to data directory", required=True)
        parser.add_argument("--pt-chart", help="physical twin chart", required=True)
        parser.add_argument("--dt-chart", help="digital twin chart", required=True)
        parser.add_argument("--runs", help="number of runs", type=int, default=1)
        args = parser.parse_args()

        config_path = os.path.expanduser(args.config)
        logging.info("[main] config file: %s", config_path)
        with open(config_path) as f:
            config = DotMap(json.load(f))

        phases_path = os.path.expanduser(args.phases)
        logging.info("[main] phases directory: %s", phases_path)

        data_root_path = os.path.expanduser(args.data)

        for i in range(args.runs):
            logging.info("[main] --- run %s: start ---", i)

            id = uuid.uuid4()
            logging.info("[main] generated uuid: %s", str(id))

            data_full_path = os.path.join(data_root_path, str(id))
            os.makedirs(data_full_path)
            logging.info("[main] created directory: %s", data_full_path)

            destination_config_path = os.path.join(data_full_path, "config.json")
            os.system("cp %s %s" % (config_path, destination_config_path))
            logging.info("[main] copied config file to: %s", data_full_path)

            phase = DotMap(
                {
                    "count": config.phase_count,
                    "pt_chart": args.pt_chart,
                    "dt_chart": args.dt_chart,
                    "startping_url": config.netprobe_startping_url,
                    "getlog_url": config.netprobe_getlog_url,
                    "path": phases_path,
                    "id": "0",
                    "wait": config.wait,
                    "duration": config.phase_duration,
                    "prometheus_url": config.prometheus_url,
                    "data_path": data_full_path,
                }
            )
            logging.info("[main] configured parameters:")
            logging.info("\tnumber of phases: %s", phase.count)
            logging.info("\tpath to phase config files: %s", phase.path)
            logging.info("\tphase duration: %s", phase.duration)
            logging.info("\tpt chart path: %s", phase.pt_chart)
            logging.info("\tdt chart path: %s", phase.dt_chart)
            logging.info("\twait time after (un)install: %s", phase.wait)
            logging.info("\tnetprobe url - start ping: %s", phase.startping_url)
            logging.info("\tnetprobe url - get log: %s", phase.getlog_url)
            logging.info("\tprometheus url: %s", phase.prometheus_url)

            utils.cleanup(phase.path, phase.wait)
            logging.info("[main] cleaned up the environment")

            for j in range(1, phase.count + 1):
                logging.info("[main] --- run %s, phase %s: start", i, j)
                phase.id = str(j)
                run(phase)
                logging.info("[main] --- run %s, phase %s: end", i, j)

            logging.info("[main] --- run %s: end ---", i)

    except Exception as e:
        logging.error(e)


if __name__ == "__main__":
    main()
