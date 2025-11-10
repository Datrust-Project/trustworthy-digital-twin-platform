# Trustworthy Digital Twin

Instructions to deploy `trustworthy-digital-twin` via `kubectl` or `helm`.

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
    --install trustworthy-digital-twin ./helm \
    -f helm/values.yaml
```
