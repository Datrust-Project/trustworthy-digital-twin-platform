import argparse
import logging
import json
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import os
import shutil

from dotmap import DotMap

PLOT_FIGSIZE_X = 14
PLOT_FIGSIZE_Y = 2
PLOT_LATENCY_NAME = "latency.pdf"
PLOT_CPU_NAME = "cpu.pdf"
PLOT_COMPUTATION_NAME = "computation.pdf"
PLOT_ODTE_NAME = "odte.pdf"

ALLOCATED_CPU = [2, 2, 0.25, 0.25, 1]


def get_config(path: str) -> DotMap:
    with open(path) as f:
        config = DotMap(json.load(f))
    return config


def alternate_background(config):
    points = int(config.phase_count * config.phase_duration)
    for i in range(config.phase_count):
        plt.axvspan(
            i * points / config.phase_count,
            (i + 1) * points / config.phase_count,
            facecolor="lightgrey" if i % 2 else "white",
            edgecolor="lightgrey" if i % 2 else "white",
        )


def get_data(plot_dir_path, target):
    csv_files = [
        os.path.join(plot_dir_path, f)
        for f in os.listdir(plot_dir_path)
        if f.endswith("-" + target + ".csv")
    ]
    logging.info("[get_data] found %d %s files", len(csv_files), target)

    # Initialize an empty list to hold dataframes
    dataframes = []

    # Load each CSV file into a dataframe and append it to the list
    for file in csv_files:
        df = pd.read_csv(file, names=["timestamp", target], skiprows=0)
        dataframes.append(df)

    # Concatenate all dataframes into one
    merged_df = pd.concat(dataframes, ignore_index=True)

    # Sort by timestamp
    merged_df.sort_values(by="timestamp", inplace=True)

    # Ensure the target column is numeric and handle non-numeric values
    merged_df[target] = pd.to_numeric(merged_df[target], errors="coerce")

    # Drop rows with NaN values in the target column
    merged_df.dropna(subset=[target], inplace=True)

    # Extract the target column as a NumPy array and round to 2 decimal points
    data = np.round(merged_df[target].to_numpy(), 2)

    return data


def convert_to_percentage(data, config, allocated):
    samples_per_phase = (config.phase_duration * config.sample_rate) + 1

    phases = []
    for i in range(config.phase_count):
        start_idx = i * samples_per_phase
        end_idx = start_idx + samples_per_phase
        phases.append(data[start_idx:end_idx])

    percentages = []
    for i, phase in enumerate(phases):
        if len(phase) != samples_per_phase:
            logging.info(
                "[convert_to_percentage] phase %d has an unexpected length %d (expected %d)",
                i,
                len(phase),
                samples_per_phase,
            )
        phase_percentage = [value / allocated[i] * 100 for value in phase]
        percentages.extend(phase_percentage)

    return percentages


def plot_2dline(path, x, xlabel, y, ylabel, config):
    # plt.figure(figsize=(PLOT_FIGSIZE_X, PLOT_FIGSIZE_Y))

    fig, ax = plt.subplots(figsize=(PLOT_FIGSIZE_X, PLOT_FIGSIZE_Y))

    alternate_background(config)

    ax.plot(x, y, linewidth=2.5)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)

    ax_top = ax.twiny()
    ax_top.set_xlabel("Epoch")
    ax_top.set_xlim(ax.get_xlim())
    ax_top.set_xticks([150, 450, 750, 1050, 1350])
    ax_top.set_xticklabels(["E1", "E2", "E3", "E4", "E5"])

    plt.savefig(path, format="pdf", bbox_inches="tight")


def create_plots(plot_dir_path, config):
    expected_points = config.phase_count * config.phase_duration

    latency = get_data(plot_dir_path, "latency")
    logging.info(
        "[create_plots] retrieved/expected points: (%d/%d)",
        len(latency),
        expected_points,
    )
    time = np.arange(0, len(latency))
    plot_2dline(
        os.path.join(plot_dir_path, PLOT_LATENCY_NAME),
        time,
        "Time [s]",
        latency,
        "Latency\n[ms]",
        config,
    )
    logging.info("[create_plots] plotted latency")

    cpu = get_data(plot_dir_path, "cpu")
    logging.info(
        "[create_plots] retrieved/expected points: (%d/%d)",
        len(cpu),
        expected_points,
    )
    time = np.arange(0, len(cpu))
    plot_2dline(
        os.path.join(plot_dir_path, PLOT_CPU_NAME),
        time,
        "Time [s]",
        convert_to_percentage(cpu, config, ALLOCATED_CPU),
        "CPU [%]",
        config,
    )
    logging.info("[create_plots] plotted cpu")

    computation = get_data(plot_dir_path, "computation")
    logging.info("[create_plots] retrieved %d computation points", len(computation))
    time = np.arange(0, len(computation))
    plot_2dline(
        os.path.join(plot_dir_path, PLOT_COMPUTATION_NAME),
        time,
        "Time [s]",
        computation,
        "Processing\nTime [ms]",
        config,
    )
    logging.info("[create_plots] plotted computation")

    odte = get_data(plot_dir_path, "odte")
    logging.info(
        "[create_plots] retrieved/expected points: (%d/%d)",
        len(odte),
        expected_points,
    )
    time = np.arange(0, len(odte))
    plot_2dline(
        os.path.join(plot_dir_path, PLOT_ODTE_NAME),
        time,
        "Time [s]",
        odte,
        "ODTE\n",
        config,
    )
    logging.info("[create_plots] plotted odte")


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    parser = argparse.ArgumentParser()
    parser.add_argument("--data", help="path to data directory", required=True)
    parser.add_argument("--plot", help="path to plot directory", required=True)
    parser.add_argument("--config", help="path to config file", default="config.json")
    parser.add_argument("--font-size", help="font size", type=int, default=12)
    args = parser.parse_args()

    base_data_dir_path = os.path.expanduser(args.data)
    logging.info("[main] data directory: %s", base_data_dir_path)

    base_plot_dir_path = os.path.expanduser(args.plot)
    logging.info("[main] plot directory: %s", base_plot_dir_path)
    os.makedirs(base_plot_dir_path, exist_ok=True)

    shutil.copytree(base_data_dir_path, base_plot_dir_path, dirs_exist_ok=True)
    logging.info("[main] copied raw data to %s", base_plot_dir_path)

    for plot_dir in os.listdir(base_plot_dir_path):
        plot_dir_path = os.path.join(base_plot_dir_path, plot_dir)
        if os.path.isdir(plot_dir_path):
            logging.info("[main] plotting data in %s", plot_dir_path)
            config_path = os.path.join(plot_dir_path, args.config)
            with open(config_path) as f:
                config = DotMap(json.load(f))
            plt.rcParams["font.size"] = args.font_size
            create_plots(plot_dir_path, config)


if __name__ == "__main__":
    main()
