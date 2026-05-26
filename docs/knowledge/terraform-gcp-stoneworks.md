# Terraform + GCP: Patrones Stoneworks

Conocimiento extraído del diseño de `grupodeacero/stoneworks-infra` (2026-05-23).
Aplica a cualquier deploy de servicios Cloud Run + Cloud SQL en los proyectos DeAcero.

---

## Proyectos GCP y restricciones

Los 4 proyectos de Stoneworks tienen `goog-terraform-provisioned: true`. Esto significa:

- **No usar `gcloud` para crear recursos** — el próximo `terraform apply` puede destruirlos
- Todo cambio de infraestructura va por PR a `grupodeacero/stoneworks-infra`
- Owner del estado Terraform: `anmartinez@deacero.com` (folder `434875201708`)

| Proyecto | Número | Servicio | Env |
|---|---|---|---|
| `dea-cornerstone-prj-dev` | 377653143743 | Lodge | dev |
| `dea-cornerstone-prj-qa` | 158619997768 | Lodge | qa |
| `dea-keystone-prj-dev` | 168020789129 | Keystone | dev |
| `dea-keystone-prj-qa` | 674654947947 | Keystone | qa |

---

## Cloud Run v2 + Cloud SQL Auth Proxy

**Provider:** `google_cloud_run_v2_service` (NO usar `google_cloud_run_service` — es v1, deprecated)

El Auth Proxy en Cloud Run v2 se configura via `volumes`, no anotaciones:

```hcl
resource "google_cloud_run_v2_service" "lodge" {
  template {
    volumes {
      name = "cloudsql"
      cloud_sql_instance {
        instances = [google_sql_database_instance.lodge_db.connection_name]
      }
    }

    containers {
      volume_mounts {
        name       = "cloudsql"
        mount_path = "/cloudsql"
      }
      env {
        name  = "DATABASE_URL"
        # Socket Unix — no TCP cuando se usa este método
        value = "postgresql+asyncpg://user:pass@/dbname?host=/cloudsql/PROJECT:REGION:INSTANCE"
      }
    }
  }
}
```

**Keystone** requiere `cpu_idle = false` porque carga el índice BM25 en RAM — el CPU no puede dormir durante request processing. También necesita `timeout = "300s"` para el cold start con el índice.

---

## Workload Identity Federation para GitHub Actions

El patrón estándar para CI/CD sin service account keys:

```hcl
# Pool y provider (creados en bootstrap.sh, no en Terraform)
# Binding que Terraform SÍ puede gestionar:
resource "google_service_accounts_iam_member" "ci_wif" {
  service_account_id = google_service_account.tf_ci.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principalSet://iam.googleapis.com/${pool_resource}/attribute.repository/${GITHUB_ORG}/${GITHUB_REPO}"
}
```

En GitHub Actions:
```yaml
- uses: google-github-actions/auth@v2
  with:
    workload_identity_provider: ${{ secrets.WIF_PROVIDER }}
    service_account: ${{ secrets.WIF_SERVICE_ACCOUNT }}
```

---

## Estructura de módulos y envs

```
stoneworks-infra/
├── modules/
│   ├── lodge/      # AR + Cloud SQL + SA + Secrets + Cloud Run
│   └── keystone/   # AR + GCS + SA + Cloud Run
└── envs/
    ├── cornerstone-dev/   # backend.tf + main.tf (llama a module.lodge)
    ├── cornerstone-qa/
    ├── keystone-dev/
    └── keystone-qa/
```

Cada env tiene su propio `backend.tf` con prefix separado:
```hcl
terraform {
  backend "gcs" {
    bucket = "stoneworks-tf-state"
    prefix = "cornerstone-dev"   # o qa, keystone-dev, keystone-qa
  }
}
```

---

## IAM mínimo por servicio

**Lodge SA (`lodge-sa@PROJECT.iam.gserviceaccount.com`):**
- `roles/cloudsql.client` — conectarse vía Auth Proxy
- `roles/secretmanager.secretAccessor` — leer secrets de OAuth y DB URL
- `roles/logging.logWriter`
- `roles/monitoring.metricWriter`

**Keystone SA (`keystone-sa@PROJECT.iam.gserviceaccount.com`):**
- `roles/storage.objectViewer` + `roles/storage.objectCreator` — corpus GCS
- `roles/aiplatform.user` — text-embedding-004 en Vertex AI
- `roles/secretmanager.secretAccessor`
- `roles/logging.logWriter` + `roles/monitoring.metricWriter`

---

## Bootstrap: qué va en Terraform y qué va antes

| Recurso | Quién lo crea | Por qué |
|---|---|---|
| Bucket de estado TF | `bootstrap.sh` (manual, Angélica) | Chicken-and-egg — TF necesita el bucket antes de `init` |
| WIF Pool + Provider | `bootstrap.sh` | Prerequisito para que CI pueda autenticarse |
| SA de CI (`terraform-ci`) | `bootstrap.sh` | Prerequisito para WIF |
| Todo lo demás | Terraform | Drift-safe y auditado |

---

## Cloud SQL: Public IP vs Private IP

Dev y QA usan **Public IP + SSL** (`ssl_mode = "ENCRYPTED_ONLY"`). Ventajas:
- No requiere VPC peering ni Service Networking API habilitada
- Cloud SQL Auth Proxy funciona igual (el proxy establece el SSL)
- El socket Unix en Cloud Run v2 es el mismo

Private IP requiere:
1. VPC con subnet en us-central1
2. `servicenetworking.googleapis.com` habilitada
3. `google_service_networking_connection` — peering con la red de Google
4. `private_network` configurado en `google_sql_database_instance`

Migrar a private IP es un cambio destructivo en Cloud SQL — la instancia se recrea. Hacerlo antes de que haya datos en producción.

---

## Secrets: placeholder vs con valor

Terraform puede crear el secret (el recurso) pero no siempre conoce el valor al momento del apply:

```hcl
# Secret con valor generado por TF (OK):
resource "random_password" "lodge_secret_key" { length = 64 }
resource "google_secret_manager_secret_version" "lodge_secret_key" {
  secret_data = random_password.lodge_secret_key.result
}

# Secret placeholder (valor se pobla manualmente después):
resource "google_secret_manager_secret" "github_client_id" {
  secret_id = "lodge-github-client-id"
  # No se crea google_secret_manager_secret_version — se puebla con gcloud después
}
```

Después del apply, poblar manualmente:
```bash
echo -n "TU_CLIENT_ID" | gcloud secrets versions add lodge-github-client-id \
  --data-file=- --project=PROJECT
```
