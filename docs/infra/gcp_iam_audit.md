<!-- [skip-adr] auditoría de permisos — no es decisión arquitectónica -->
# Auditoría de Permisos GCP — jalban-ext@deacero.com

**Fecha:** 2026-05-23  
**Cuenta auditada:** `jalban-ext@deacero.com`  
**Método:** Pruebas de lectura por API (ninguna operación de escritura ejecutada)

---

## Hallazgo crítico — Proyectos Terraform-provisioned

Todos los proyectos fueron creados y son gestionados por Terraform:

```json
"goog-terraform-provisioned": "true"
```

**Implicación directa:** La creación de recursos (Cloud Run services, Cloud SQL, Artifact Registry, buckets, service accounts) debe ir por el mismo pipeline Terraform — no por `gcloud` manual. Crear recursos fuera de Terraform generará drift en el estado y puede resultar en recursos destruidos en el próximo `terraform apply`.

**Owner de los proyectos:** `anmartinez@deacero.com` (label `owner` en todos los proyectos).  
**Coordinación requerida:** Cualquier provisioning nuevo debe coordinarse con `anmartinez@deacero.com` o el equipo que controla el repo Terraform.

---

## Metadata de los proyectos

| Project ID | Number | Folder | Owner (label) | App (label) | Cost Center |
|---|---|---|---|---|---|
| `dea-cornerstone-prj-dev` | 377653143743 | 434875201708 | anmartinez | dea-cornerstone | crc_632 |
| `dea-cornerstone-prj-qa` | 158619997768 | 434875201708 | anmartinez | dea-cornerstone | crc_632 |
| `dea-keystone-prj-dev` | 168020789129 | 434875201708 | anmartinez | dea-keystone | crc_632 |
| `dea-keystone-prj-qa` | 674654947947 | 434875201708 | anmartinez | dea-keystone | crc_632 |

Todos bajo el mismo folder `434875201708` dentro de la organización DeAcero.

---

## Permisos confirmados de jalban-ext@deacero.com

### ✅ Permisos que SÍ tenemos

| Operación | API Permission | Verificado en |
|---|---|---|
| Listar proyectos | `resourcemanager.projects.list` | Todos los proyectos |
| Describir proyectos (metadata, labels) | `resourcemanager.projects.get` | Todos los proyectos |
| Listar APIs habilitadas | `serviceusage.services.list` | Todos los proyectos |
| Listar Cloud Run services | `run.services.list` | dea-cornerstone-prj-dev |
| Listar Cloud Build builds | `cloudbuild.builds.list` | dea-cornerstone-prj-dev |
| Listar Cloud Build triggers | `cloudbuild.builds.list` | dea-cornerstone-prj-dev |
| Listar Secret Manager secrets (nombres) | `secretmanager.secrets.list` | dea-cornerstone-prj-dev |
| Listar Artifact Registry repos | `artifactregistry.repositories.list` | Todos los proyectos |
| Listar Cloud SQL instances | `cloudsql.instances.list` | Todos los proyectos |
| Listar Cloud Run regions disponibles | `run.locations.list` | dea-cornerstone-prj-dev |

### ❌ Permisos que NO tenemos

| Operación | API Permission faltante | Error observado |
|---|---|---|
| Leer IAM policy del proyecto | `resourcemanager.projects.getIamPolicy` | Permission denied |
| Listar service accounts | `iam.serviceAccounts.list` | Permission denied |
| Listar GCS buckets | `storage.buckets.list` | 403 — permission denied |
| Leer valores de secrets | `secretmanager.versions.access` | No probado (implicado por el patrón) |
| Acceder dashboards de Monitoring | `monitoring.dashboards.get` + `serviceusage.services.use` | Permission denied |
| Crear/modificar cualquier recurso | (múltiples) | No probado por precaución |

---

## Rol inferido

El patrón de permisos (listar recursos pero no leer IAM ni GCS buckets ni Monitoring dashboards) no corresponde exactamente a ningún rol predefinido de Google.

**Hipótesis más probable:** Rol **custom de lectura restringida** o `roles/viewer` con exclusiones explícitas vía condiciones IAM a nivel de folder o con permisos heredados de forma parcial.

Lo que SÍ es consistente con `roles/viewer`:
- Listar Cloud Run, Cloud Build, Artifact Registry, Cloud SQL, Secret Manager ✅

Lo que NO es consistente con `roles/viewer` estándar:
- `roles/viewer` incluye `resourcemanager.projects.getIamPolicy` — y nosotros NO lo tenemos ❌
- `roles/viewer` incluye `storage.buckets.list` — y nosotros NO lo tenemos ❌
- Esto sugiere un **custom role** o una org-level policy que restringe permisos IAM y Storage admin

---

## Implicaciones para el deploy

### Qué podemos hacer con los permisos actuales

| Acción | ¿Podemos? | Nota |
|---|---|---|
| Verificar estado actual de los proyectos | ✅ | Lecturas ya ejecutadas |
| Ver qué Cloud Run services existen | ✅ | Todos vacíos actualmente |
| Ver qué triggers de Cloud Build existen | ✅ | Ninguno configurado |
| Ver qué secrets existen | ✅ | Ninguno — todos limpios |
| Monitorear logs de Cloud Run post-deploy | ⚠️ Probablemente sí | Cloud Logging debería estar incluido en el rol, pero no confirmado |
| Hacer `gcloud run deploy` | ❌ Probablemente no | No tenemos `run.services.create` — no probado |
| Crear Artifact Registry repos | ❌ Probablemente no | No tenemos `artifactregistry.repositories.create` |
| Crear Cloud SQL instances | ❌ Probablemente no | No tenemos `cloudsql.instances.create` |
| Crear secrets | ❌ Probablemente no | No tenemos `secretmanager.secrets.create` |
| Crear service accounts | ❌ Definitivamente no | `iam.serviceAccounts.list` ya falló |

### Qué necesitamos solicitar a anmartinez@deacero.com (o equipo Terraform)

Ver `gcp_deploy_design.md` para el inventario completo. Mínimo para el primer deploy:

```
Artifact Registry:
  - roles/artifactregistry.writer sobre cada repo (para Cloud Build SA)

Cloud Run:
  - roles/run.developer sobre los proyectos (para Cloud Build SA y jalban-ext si deploymamos desde CI)

Cloud SQL:
  - Provisioning de instancias (requiere roles/cloudsql.admin o via Terraform)

IAM:
  - roles/iam.serviceAccountAdmin o al menos roles/iam.serviceAccountCreator
    para crear los SAs de Lodge y Keystone

Secret Manager:
  - roles/secretmanager.admin para crear y versionar los secrets iniciales
```

---

## Recomendación de escalamiento

Antes de ejecutar cualquier recurso:

1. **Ubicar el repo Terraform** que gestiona estos proyectos — probablemente en la org `grupodeacero` o en la enterprise `deacero-tyd`. Coordinarse con `anmartinez@deacero.com`.

2. **Solicitar acceso de deploy** para `jalban-ext@deacero.com`: al menos `roles/run.developer` + `roles/artifactregistry.writer` si queremos hacer deploys manuales o supervisar CI. O bien, que el pipeline Terraform sea el único que ejecuta writes.

3. **Decidir el modelo de ejecución Terraform:**
   - ¿Terraform Cloud / Terraform Enterprise (el equipo lo ejecuta)?
   - ¿GitHub Actions + Workload Identity Federation (CI ejecuta Terraform)?
   - ¿Local manual con cuenta privilegiada (anmartinez)?

   La respuesta determina qué permisos necesita jalban-ext vs cuáles quedan en la cuenta de anmartinez.

---

## Resumen para solicitar a anmartinez / equipo de infra

> Necesitamos provisionar los siguientes recursos en los 4 proyectos GCP para el deploy de Lodge (cornerstone) y Keystone. Los proyectos están limpios y las APIs necesarias ya están habilitadas. El diseño completo está en `docs/infra/gcp_deploy_design.md`.
>
> Permisos mínimos para que `jalban-ext@deacero.com` pueda operar sin acceso Terraform:
> - `roles/run.developer` en cornerstone y keystone projects
> - `roles/artifactregistry.writer` en los 4 proyectos
> - `roles/secretmanager.secretAccessor` en los 4 proyectos (para debug)
> - `roles/cloudbuild.builds.editor` en los 4 proyectos (para lanzar builds manualmente)
>
> Alternativamente: coordinamos los recursos vía PR al repo Terraform y `anmartinez` ejecuta el apply.
