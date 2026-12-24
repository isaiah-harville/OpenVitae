# OpenVitae Helm chart

Deploys OpenVitae (FastAPI **api** + SvelteKit **frontend**) to Kubernetes, with an
optional in-cluster **PostgreSQL** and **S3 store** that mirror the Docker Compose
stack. Both run as StatefulSets backed by PersistentVolumeClaims, so **their data
survives pod restarts and `helm upgrade`.**

The in-cluster S3 store is SeaweedFS. Its values still live under `minio.*` for
compatibility with existing overrides. Releases before 1.1.0 ran MinIO, whose images
are no longer published. Upgrading such a release starts with an empty store, so
download a backup from **Admin → Data** first and restore it afterwards.

## Quick start

Install from the OCI registry (published on `v*` tags), or from a local checkout:

```sh
# From GHCR (OCI)
helm install openvitae oci://ghcr.io/isaiah-harville/charts/openvitae --version 0.1.0 \
  --namespace openvitae --create-namespace \
  --set auth.jwtSecret=$(openssl rand -hex 32) \
  --set auth.admin.password='a-strong-password'

# Or from this repo
helm install openvitae ./helm/openvitae \
  --namespace openvitae --create-namespace \
  --set auth.jwtSecret=$(openssl rand -hex 32) \
  --set auth.admin.password='a-strong-password'
```

Then port-forward the frontend (or enable an ingress):

```sh
kubectl -n openvitae port-forward svc/openvitae-frontend 3000:3000
```

## Data persistence — what survives what

| Action | Postgres / S3 store data |
| --- | --- |
| Pod crash / reschedule | **Kept** (PVC reattaches) |
| `kubectl rollout restart` / image update | **Kept** |
| `helm upgrade` | **Kept** |
| `helm uninstall` | **Kept** — StatefulSet PVCs are *not* auto-deleted; remove them manually if you really want the data gone |

The app never wipes data on boot: schema changes are applied with Alembic
(`upgrade head`, additive only) and seeding only inserts the admin user / default
config when they are absent. The only destructive path is the admin-initiated
**Restore**.

> Production: use real backups (the admin **Backup** export, or volume snapshots).
> A PVC is not a backup.

## Storage classes / Longhorn

Every PVC honors a storage class. Set one globally or per component:

```sh
# Put everything on Longhorn
helm install openvitae ./helm/openvitae --set global.storageClass=longhorn

# Or per component
helm install openvitae ./helm/openvitae \
  --set postgres.persistence.storageClass=longhorn \
  --set minio.persistence.storageClass=longhorn
```

Longhorn notes (the defaults are already compatible):

- Volumes are **ReadWriteOnce** and each stateful component runs a **single
  replica**, which is what Longhorn block volumes expect.
- Postgres stores data under a `PGDATA` subdirectory, so Longhorn's `lost+found`
  doesn't trip Postgres' "data directory not empty" check.
- Size the volumes via `postgres.persistence.size` / `minio.persistence.size`;
  Longhorn's own replica count/locality is configured in the StorageClass.

## External database / object storage

Disable the bundled services to use managed ones:

```sh
helm install openvitae ./helm/openvitae \
  --set postgres.enabled=false \
  --set externalDatabase.url='postgresql+psycopg2://user:pass@host:5432/openvitae' \
  --set minio.enabled=false \
  --set externalS3.endpointUrl=https://s3.amazonaws.com \
  --set externalS3.accessKey=... --set externalS3.secretKey=... \
  --set externalS3.bucket=my-bucket --set externalS3.region=us-east-1 \
  --set publicS3Url=https://my-bucket.s3.amazonaws.com
```

## Ingress and the object-storage URL (important)

Headshots and PDFs are served via **presigned URLs the browser opens directly**,
so the object-storage endpoint must be reachable from clients — not just from
inside the cluster. Set `publicS3Url`, or give the S3 store its own ingress host:

```sh
helm install openvitae ./helm/openvitae \
  --set ingress.enabled=true \
  --set ingress.host=cv.example.com \
  --set ingress.s3Host=s3.example.com \
  --set ingress.tls.enabled=true
```

With `ingress.s3Host` set, `publicS3Url` defaults to that host automatically.

## Environment / `.env`

Every variable from the app's `.env` is configurable. The common ones have
dedicated values (`auth.*`, `corsOrigins`, the `postgres`/`minio`/`externalS3`
blocks, ingress-derived `S3_*`/`CORS_ORIGINS`). Anything else — or any future
key — goes through `extraEnv`, which is merged into the API config and overrides
the chart-derived values on a key clash:

```yaml
extraEnv:
  ENVIRONMENT: production
  PRESIGNED_URL_EXPIRE_SECONDS: "3600"
  APP_NAME: "Jane Doe — CV"

frontend:
  extraEnv:
    HOST: 0.0.0.0
```

Non-secret env lands in a ConfigMap; secret env (`JWT_SECRET`, `ADMIN_PASSWORD`,
`DATABASE_URL`, S3 keys) lands in a Secret — supply those via `existingSecret`
or, under Flux, `valuesFrom` (so nothing sensitive sits in plaintext values).

## Secrets

Sensitive env (`DATABASE_URL`, `JWT_SECRET`, `ADMIN_PASSWORD`, S3 keys) is
rendered into a Secret. To manage it yourself, create a Secret with the keys
`DATABASE_URL`, `JWT_SECRET`, `ADMIN_PASSWORD`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`
and optionally `API_TOKEN`, and set `existingSecret=<name>`.

## Log in through a proxy

By default the admin logs in with a password (`auth.mode=jwt`). With `auth.mode=proxy` the
app trusts a forward-auth proxy, such as Authelia or Authentik, that sends the identity as
request headers:

```yaml
auth:
  mode: proxy
  proxy:
    emailHeader: Remote-Email
    groupsHeader: Remote-Groups
ingress:
  enabled: true
  protectedAnnotations:
    traefik.ingress.kubernetes.io/router.middlewares: apps-authelia-forwardauth@kubernetescrd
```

> The proxy must remove or overwrite these headers on incoming requests. Otherwise a visitor
> can send `Remote-Email` and pose as the admin. Forward-auth middlewares that set
> `authResponseHeaders` do this.

`protectedAnnotations` adds a second Ingress that puts only `ingress.protectedPaths` (`/admin`
and `/api`) behind the proxy. The public site and the S3 host stay open. Automation that uses
`auth.apiToken` can't pass the proxy, so let it reach the API by an internal route.

## Other options

| Value | Meaning |
| --- | --- |
| `imagePullSecrets` | Pull secrets for every pod, such as `[{name: ghcr-pull-secret}]` |
| `api.image.tag`, `frontend.image.tag` | The chart's `appVersion` when empty. `latest` follows `main`. |
| `auth.apiToken` | A token for automation, such as the MCP server, sent as `Authorization: Bearer <token>`. Empty turns it off. |
| `corsOrigins` | Origins that the API accepts, separated by commas. The ingress host when empty. |
| `publicS3Url` | When empty and without `ingress.s3Host`, the address inside the cluster, which browsers can't reach |

[values.yaml](values.yaml) lists every key with its default.
