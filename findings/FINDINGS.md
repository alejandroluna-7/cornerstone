# Findings Ledger

Registro acumulativo de hallazgos de investigación, auditorías y decisiones operativas.
Cada entrada sigue el protocolo de aprendizaje: Hallazgo → FINDINGS.md → knowledge/ → ADR (si aplica).

---

## FIN-001 — GCP IAM: Rol custom de lectura en proyectos Terraform-provisioned

**Fecha:** 2026-05-23  
**Contexto:** Auditoría de permisos de `jalban-ext@deacero.com` en los 4 proyectos GCP de Stoneworks  
**Método:** Pruebas de lectura por API — sin operaciones de escritura

### Hallazgo

Todos los proyectos tienen el label `goog-terraform-provisioned: true`. El patrón de permisos de `jalban-ext` no corresponde a `roles/viewer` estándar:

- `roles/viewer` **incluye** `resourcemanager.projects.getIamPolicy` — jalban-ext **NO** lo tiene
- `roles/viewer` **incluye** `storage.buckets.list` — jalban-ext **NO** lo tiene
- Hipótesis: rol custom de lectura restringida o condiciones IAM a nivel de folder

### Implicación operativa

**Ningún recurso debe crearse con `gcloud` directamente.** Todos los proyectos son Terraform-provisioned — cualquier write fuera de Terraform genera drift y puede ser destruido en el próximo `apply`.

### Resolución

Ver `docs/infra/gcp_iam_audit.md` y `docs/infra/gcp_deploy_design.md`.  
Issue de escalamiento: `grupodeacero/cornerstone#468` asignado a `@anmartinez_deacero`.

---

## FIN-002 — Cloud Run v2: Cloud SQL Auth Proxy via volumes (no annotations v1)

**Fecha:** 2026-05-23  
**Contexto:** Diseño de módulo Terraform para Lodge (Cloud Run + Cloud SQL)

### Hallazgo

Cloud Run **v2** (`google_cloud_run_v2_service`) usa un modelo de volúmenes diferente a v1 para conectar Cloud SQL Auth Proxy:

**v1 (deprecated):**
```hcl
# annotations en el template — NO usar
annotations = {
  "run.googleapis.com/cloudsql-instances" = "project:region:instance"
}
```

**v2 (correcto):**
```hcl
volumes {
  name = "cloudsql"
  cloud_sql_instance {
    instances = [google_sql_database_instance.lodge_db.connection_name]
  }
}
# + volume_mounts en el container
volume_mounts {
  name       = "cloudsql"
  mount_path = "/cloudsql"
}
```

### Implicación operativa

La connection string de la DB debe usar el socket Unix:
```
postgresql+asyncpg://user:password@/dbname?host=/cloudsql/project:region:instance
```

No usar `localhost` — el proxy escucha en el socket Unix, no en TCP cuando se usa el método v2.

---

## FIN-003 — Workload Identity Federation: SSH vs token para push desde CI

**Fecha:** 2026-05-23  
**Contexto:** Push al repo `grupodeacero/stoneworks-infra` desde la sesión de desarrollo

### Hallazgo

La clave SSH de la máquina está vinculada a la cuenta `ElCuboNegro` (personal), no a `jalban-ext_deacero` (corporativa). Para operaciones git hacia repos de `grupodeacero` desde esta máquina:

- **SSH falla** — la clave autentica como ElCuboNegro que no tiene acceso al org corporativo
- **HTTPS con token de gh CLI funciona** — `gh auth token` devuelve el token de jalban-ext_deacero (cuenta activa)

### Workaround documentado

```bash
TOKEN=$(gh auth token --hostname github.com)
git remote set-url origin "https://jalban-ext_deacero:${TOKEN}@github.com/grupodeacero/REPO.git"
git push -u origin main
git remote set-url origin git@github.com:grupodeacero/REPO.git  # restaurar SSH
```

### Resolución permanente recomendada

Configurar una segunda clave SSH en `~/.ssh/config` vinculada a `jalban-ext_deacero`:
```
Host github-corp
  HostName github.com
  User git
  IdentityFile ~/.ssh/id_rsa_deacero
```

---

## FIN-004 — Terraform state: chicken-and-egg con GCS bucket

**Fecha:** 2026-05-23  
**Contexto:** Bootstrap de infraestructura Terraform para Stoneworks

### Hallazgo

El backend de Terraform requiere que el bucket GCS exista **antes** del primer `terraform init`. Pero Terraform es el que gestiona los recursos GCP. Esto crea una dependencia circular para el primer deploy.

### Patrón resuelto

Separar el bootstrap en dos fases:

1. **Bootstrap manual** (`scripts/bootstrap.sh` — ejecutado por Angélica una sola vez):
   - Crea el bucket GCS con `gcloud storage buckets create`
   - Crea la Service Account de CI
   - Configura Workload Identity Federation
   - Otorga permisos a la SA

2. **Terraform-managed** (todo lo demás):
   - Artifact Registry, Cloud SQL, Service Accounts de servicios, Cloud Run, Secret Manager

El bucket de estado **no se gestiona con Terraform** para evitar el bootstrap circular.

---
