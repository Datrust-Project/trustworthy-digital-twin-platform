#!/bin/bash

python run.py \
    --config config-run.json \
    --phases config \
    --data data \
    --pt-chart ../physical-twin-emulator/helm/ \
    --dt-chart ../digital-twin-iiot-device/helm/ \
    --runs 5