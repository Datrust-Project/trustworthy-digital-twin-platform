# Net Probe

## Overview

Net probe is a wrapper around `ping` to provide a consistent output format for network latency measurements. It is designed to be used in scripts and automated systems where parsing the output of `ping` can be cumbersome due to variations across different operating systems.

## Docker

You can build a Docker image for net probe using the provided Dockerfile:

```bash
$ docker build -t net-probe .
```

## Kubernetes

You can deploy `net-probe` in a Kubernetes cluster using the provided YAML configuration files. Use the following commands:

```bash
$ kubectl apply -f k8s/deployment.yml
$ kubectl apply -f k8s/service.yml
```

## Helm

You can also deploy `net-probe` using Helm. Use the following command:

```bash
$ helm upgrade \
    --install net-probe ./helm \
    -f helm/values.yaml
```
