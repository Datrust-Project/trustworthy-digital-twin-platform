# Evaluation

This directory contains scripts and instructions to evaluate the trustworthy digital twin platform.

## Prequisites

Create a virtual environment and install the required packages:

```bash
$ python3 -m venv venv
$ source venv/bin/activate
$ pip install -r requirements.txt
```

Set up the kubernetes cluster, e.g., using `kubemake` (see [this](../kubemake/README.md) for instructions).

Upload [this](./grafana/2025-tii-1738076834366.json) dashboard to Grafana.

## Execution

Configure the parameters in `run.sh` as needed, then run:

```bash
$ ./run.sh
```

## Real-time Monitoring

During execution, the results will be sent to the Prometheus instance in the cluster and can be visualized using Grafana. Use the uploaded dashboard to monitor the results.

## Data Analysis

After the execution, configure the parameters in `plot.sh` as needed, then run:

```bash
$ ./plot.sh
```
