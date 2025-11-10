# Trusworthy Digital Twin Platform

## Repository layout

- [`kubemake/`](./kubemake/README.md): Ansible project to set up a local Kubernetes cluster for testing
- [`mosquitto/`](./mosquitto/README.md): Eclipse Mosquitto MQTT broker configuration files
- [`trustworthy-digital-twin/`](./trustworthy-digital-twin/README.md): trustworthy digital twin configuration files
- [`net-probe/`](./net-probe/README.md): network probe application and configuration files
- [`evaluation/`](./evaluation/README.md): scripts and configuration files to evaluate the platform

## Instructions

Each directory contains a `README.md` file with instructions to deploy or use the respective component. 

To evaluate the trustworthy digital twin platform:

1. First, follow the instructions in the [`kubemake/`](./kubemake/README.md) directory to set up a Kubernetes cluster.
2. Then, follow the instructions in the [`mosquitto/`](./mosquitto/README.md) directory to deploy the Mosquitto broker and the [`net-probe/`](./net-probe/README.md) directory to deploy the network probe.
3. Finally, follow the instructions in the [`evaluation/`](./evaluation/README.md) directory. Trustworthy digital twins will be automatically deployed as part of the evaluation process.
