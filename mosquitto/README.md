# Mosquitto

Instructions to deploy the Mosquitto broker via `kubectl` or `helm`.

## Kubernetes

Use the following commands:

```bash
$ kubectl apply -f k8s/config-map.yml
$ kubectl apply -f k8s/deployment.yml
$ kubectl apply -f k8s/service.yml
```

## Helm

Use the following commands:

```bash
$ helm upgrade \
    --install mosquitto ./helm \
    -f helm/values.yaml
```
