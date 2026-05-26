# ADR-0111: Terraform GCP Deploy Model for Stoneworks

| Field | Value |
|---|---|
| **Status** | Accepted |
| **Date** | 2026-05-23 |
| **Deciders** | Juan Jose Alban Ortiz, Architect |
| **Related** | ADR-0015 (Kubernetes ecosystem — superseded for GCP), ADR-0073 (v1.x architecture), ADR-0047 (Agent GitOps gate) |
| **Implements** | `docs/infra/gcp_deploy_design.md`, `grupodeacero/stoneworks-infra` |

---

## Context and Problem Statement

Con la consolidación de la arquitectura Stoneworks v1.x (Lodge + Keystone + cornerstone-agents + deacero-context), necesitamos un modelo de deploy para los 4 proyectos GCP existentes (`dea-cornerstone-prj-{dev,qa}` y `dea-keystone-prj-{dev,qa}`).

Los proyectos ya son Terraform-provisioned (`goog-terraform-provisioned: true`), propiedad de `anmartinez@deacero.com`, y están vacíos de recursos. La cuenta operativa `jalban-ext@deacero.com` tiene permisos de lectura amplia pero no puede crear recursos.

**La pregunta:** ¿Cómo estructura el equipo el IaC, el modelo de ejecución de Terraform, y la autenticación de CI/CD?

---

## Decision Drivers

- Los proyectos son Terraform-provisioned — cualquier recurso creado fuera de Terraform puede ser destruido en el próximo `apply`
- `jalban-ext@deacero.com` no tiene permisos de escritura — se necesita una SA de CI con los permisos correctos
- Principio de least privilege — SAs de servicio (Lodge, Keystone) deben tener solo los roles que necesitan
- No hay service account keys en disco ni en repos — se requiere Workload Identity Federation
- Bootstrap único (Angélica) — el equipo no debe depender de ejecutar comandos manuales en cada deploy

---

## Considered Options

### Option A — Cloud Build triggers (nativo GCP)
Terraform ejecutado por Cloud Build triggers en cada proyecto.
- Bad: Cloud Build no tiene acceso cross-project a un estado central fácilmente
- Bad: Requiere configurar triggers con credenciales en cada proyecto — más overhead de bootstrap
- Bad: No hay preview de plan en PRs (la UX de developer es peor)

### Option B — Terraform Cloud / Terraform Enterprise
Ejecución remota gestionada por HashiCorp.
- Good: plan/apply en la nube, no en el runner de CI
- Bad: costo adicional para una org pequeña
- Bad: requiere configurar workspace por env — overhead similar al bootstrap propio

### Option C — GitHub Actions + Workload Identity Federation ✓ (elegida)
GitHub Actions ejecuta `terraform plan/apply` usando WIF para autenticarse en GCP sin keys.
- Good: integración nativa con el repo — plan como comentario en PRs
- Good: WIF elimina las SA keys de disco y de secretos
- Good: GitHub Environments para aprobación manual antes de apply en QA
- Good: `workflow_dispatch` para apply manual por env cuando se necesite
- Neutral: requiere bootstrap único por Angélica (WIF pool + SA de CI)

---

## Decision Outcome

**Elegida: Option C — GitHub Actions + Workload Identity Federation.**

El repo `grupodeacero/stoneworks-infra` es el único lugar donde se define y aplica la infraestructura de los 4 proyectos GCP.

---

## Normative Specification

### Estructura del repo

```
stoneworks-infra/
├── modules/lodge/        # Módulo reutilizable: AR, Cloud SQL, SA, Secrets, Cloud Run
├── modules/keystone/     # Módulo reutilizable: AR, GCS, SA, Cloud Run
├── envs/
│   ├── cornerstone-dev/  # Lodge en dea-cornerstone-prj-dev
│   ├── cornerstone-qa/   # Lodge en dea-cornerstone-prj-qa
│   ├── keystone-dev/     # Keystone en dea-keystone-prj-dev
│   └── keystone-qa/      # Keystone en dea-keystone-prj-qa
├── scripts/bootstrap.sh  # Ejecutar UNA VEZ por anmartinez@deacero.com
└── .github/workflows/terraform.yml
```

### Tecnologías por servicio

| Servicio | Compute | Base de datos | Storage | Auth |
|---|---|---|---|---|
| Lodge | Cloud Run v2 (512Mi, 1 CPU) | Cloud SQL PG15 (Auth Proxy via volumes) | — | Secret Manager (OAuth + JWT) |
| Keystone | Cloud Run v2 (2Gi, 2 CPU, 300s timeout) | — | GCS bucket (corpus) | Vertex AI text-embedding-004 |

### Cloud Run v2 mandatories

- Provider: `google_cloud_run_v2_service` (no `google_cloud_run_service`)
- Cloud SQL Auth Proxy: via `volumes { cloud_sql_instance }` — **no** anotaciones v1
- Socket URL para DB: `postgresql+asyncpg://user:pass@/db?host=/cloudsql/CONNECTION_NAME`
- `allowUnauthenticated: false` en ambos servicios — tráfico solo desde SAs autorizadas
- Keystone: `cpu_idle = false` (índice BM25 en RAM) + `timeout = "300s"`

### Cloud SQL

Dev y QA usan Public IP + SSL (`ENCRYPTED_ONLY`) para simplicidad. Migrar a Private IP requiere VPC peering — decisión diferida hasta que haya datos en producción.

### Modelo de ejecución CI

| Evento | Acción |
|---|---|
| PR abierto/actualizado | `terraform plan` por cada env afectado → comentario en PR |
| Merge a `main` | `terraform apply` automático en dev; requiere aprobación en qa (GitHub Environment) |
| `workflow_dispatch` | Plan o apply manual para un env específico |

### Bootstrap (prerequisito — ejecutar antes del primer apply)

`scripts/bootstrap.sh` crea:
1. Bucket GCS `stoneworks-tf-state` en `dea-cornerstone-prj-dev`
2. SA `terraform-ci@dea-cornerstone-prj-dev.iam.gserviceaccount.com`
3. Permisos de la SA en los 4 proyectos (Editor + IAM Admin + SA Admin)
4. WIF Pool + Provider + Binding para `grupodeacero/stoneworks-infra`

El bucket de estado **no se gestiona con Terraform** para evitar la dependencia circular.

---

## Consequences

### Positive

- Todos los recursos GCP son auditables vía git history del repo de infra
- WIF elimina el riesgo de SA keys comprometidas en CI
- El módulo por servicio permite instanciar el mismo stack en múltiples envs con variables mínimas
- GitHub Environments con aprobación manual previene deploys accidentales a QA

### Negative

- Bootstrap único requiere intervención de Angélica — bloqueante hasta que ejecute el script
- Cloud SQL con Public IP no es ideal para producción — deuda técnica documentada en FIN-001
- Los placeholder secrets de OAuth requieren paso manual post-apply

### Deferred

- Private IP para Cloud SQL (requiere VPC peering con anmartinez)
- Cloud Build triggers para build/push de imágenes Docker (cornerstone#468)
- ADR para el modelo de deploy de Lodge y Keystone a nivel de aplicación (imagen, variables de app)

---

## Links

- Repo: `grupodeacero/stoneworks-infra`
- Diseño detallado: `docs/infra/gcp_deploy_design.md`
- Auditoría IAM: `docs/infra/gcp_iam_audit.md`
- Issue de permisos: `grupodeacero/cornerstone#468`
- Knowledge article: `docs/knowledge/terraform-gcp-stoneworks.md`
- Findings: `findings/FINDINGS.md` (FIN-001 a FIN-004)
