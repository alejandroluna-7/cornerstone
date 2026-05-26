<!-- [skip-adr] infrastructure design — no es una decisión arquitectónica aislada; ver ADR-0089 y futuros ADRs de infra -->
# GCP Deploy Design — Stoneworks Ecosystem

**Fecha:** 2026-05-23  
**Scope:** Lodge (plataforma) + Keystone (conocimiento) en GCP  
**Método de deploy:** Artifact Registry + Cloud Run + Cloud SQL + Cloud Storage

---

## Estado actual de los proyectos

| Project ID | Número | APIs clave habilitadas | Recursos existentes |
|---|---|---|---|
| `dea-cornerstone-prj-dev` | 377653143743 | Artifact Registry, Cloud Run, Cloud Build, Secret Manager, Cloud SQL, Vertex AI | Ninguno — estado limpio |
| `dea-cornerstone-prj-qa` | 158619997768 | Ídem | Ninguno — estado limpio |
| `dea-keystone-prj-dev` | 168020789129 | Ídem | Ninguno — estado limpio |
| `dea-keystone-prj-qa` | 674654947947 | Ídem | Ninguno — estado limpio |

> **Nota:** `containerregistry.googleapis.com` está habilitado pero es legacy (deprecado por Google). Se usará `artifactregistry.googleapis.com` como registry principal.

> **Vertex AI:** Habilitado en los 4 proyectos — Keystone puede usar `text-embedding-004` (Gemini) sin habilitar APIs adicionales.

---

## Mapa de servicios por proyecto

```
dea-cornerstone-prj-*              dea-keystone-prj-*
┌─────────────────────────┐        ┌─────────────────────────┐
│  Lodge (FastAPI)         │        │  Keystone (FastAPI MCP)  │
│  Cloud Run               │        │  Cloud Run               │
│  ┌───────────────────┐   │        │  ┌───────────────────┐   │
│  │ /api/v1/*         │   │        │  │ /mcp  (6 tools)   │   │
│  │ /mcp  (catalog)   │   │        │  │ /health           │   │
│  │ /ui   (frontend)  │   │        │  └───────────────────┘   │
│  └───────────────────┘   │        │           │               │
│           │               │        │    Cloud Storage          │
│     Cloud SQL             │        │  deacero-context corpus   │
│   PostgreSQL 15           │        │  (.md Obsidian files)     │
│           │               │        │           │               │
│   Secret Manager          │        │   Vertex AI               │
│  (tokens, DB creds)       │        │  text-embedding-004       │
│           │               │        │           │               │
│   Artifact Registry       │        │   Artifact Registry       │
│   (lodge image)           │        │   (keystone image)        │
│           │               │        │           │               │
│   Cloud Build             │        │   Cloud Build             │
│  (CI desde grupodeacero)  │        │  (CI desde grupodeacero)  │
└─────────────────────────┘        └─────────────────────────┘
         ↕ Lodge MCP endpoint               ↕ Keystone MCP tools
    Agentes en proyectos cornerstone ←──────┘
```

---

## Región

**Región propuesta:** `us-central1` (Iowa)

Justificación: menor latencia desde México (~20ms), mayor disponibilidad de servicios GCP (Cloud SQL, Cloud Run Gen2, Vertex AI), costo más bajo vs `northamerica-northeast1`. Sin requerimientos de data residency en GDPR o LGPD que obliguen otra región.

---

## Diseño detallado por componente

### 1. Artifact Registry

Un repositorio Docker por proyecto. Naming convention uniforme.

| Proyecto | Registry ID | URL completa |
|---|---|---|
| dea-cornerstone-prj-dev | `deagentic-images` | `us-central1-docker.pkg.dev/dea-cornerstone-prj-dev/deagentic-images` |
| dea-cornerstone-prj-qa | `deagentic-images` | `us-central1-docker.pkg.dev/dea-cornerstone-prj-qa/deagentic-images` |
| dea-keystone-prj-dev | `deagentic-images` | `us-central1-docker.pkg.dev/dea-keystone-prj-dev/deagentic-images` |
| dea-keystone-prj-qa | `deagentic-images` | `us-central1-docker.pkg.dev/dea-keystone-prj-qa/deagentic-images` |

**Imagen tags:**
- `lodge:latest` / `lodge:{semver}` en cornerstone projects
- `keystone:latest` / `keystone:{semver}` en keystone projects

---

### 2. Cloud SQL — Lodge (cornerstone projects únicamente)

Lodge requiere PostgreSQL. Keystone no usa SQL (usa índice en memoria + GCS).

| Campo | Dev | QA |
|---|---|---|
| Instance name | `lodge-db-dev` | `lodge-db-qa` |
| Versión | PostgreSQL 15 | PostgreSQL 15 |
| Tier | `db-f1-micro` (dev) | `db-g1-small` (qa) |
| Storage | 10 GB SSD | 20 GB SSD |
| HA | No (dev) | No (qa — habilitar en prod) |
| Backup | Diario (retención 7 días) | Diario (retención 14 días) |
| IP | **Privada** (sin IP pública) | **Privada** |
| Flags | `max_connections=100` | `max_connections=200` |

**Conexión Cloud Run → Cloud SQL:**  
Usar **Cloud SQL Auth Proxy** via integración nativa de Cloud Run (`--add-cloudsql-instances`). No requiere VPC connector — Cloud Run accede via socket Unix al proxy sidecar.

```
Cloud Run (Lodge) 
    └── Cloud SQL Auth Proxy (sidecar automático)
             └── Cloud SQL Private IP
```

Base de datos y usuario por ambiente:

```sql
-- Dev
CREATE DATABASE lodge_dev;
CREATE USER lodge_dev WITH PASSWORD '<secret>';
GRANT ALL PRIVILEGES ON DATABASE lodge_dev TO lodge_dev;

-- QA
CREATE DATABASE lodge_qa;
CREATE USER lodge_qa WITH PASSWORD '<secret>';
GRANT ALL PRIVILEGES ON DATABASE lodge_qa TO lodge_qa;
```

---

### 3. Cloud Storage — Keystone corpus (keystone projects únicamente)

El corpus `deacero-context` (archivos `.md` Obsidian-compatible) vive en GCS. Keystone lo monta/lee al indexar.

| Campo | Dev | QA |
|---|---|---|
| Bucket name | `dea-keystone-corpus-dev` | `dea-keystone-corpus-qa` |
| Location | `us-central1` | `us-central1` |
| Storage class | Standard | Standard |
| Versioning | Habilitado | Habilitado |
| Acceso | Uniform (no ACLs) | Uniform |
| Lifecycle | Borrar versiones > 30 días | Borrar versiones > 60 días |

**Sync desde GitHub:**  
`deacero-context` es un repo privado de `grupodeacero`. El corpus se sincroniza a GCS vía Cloud Build trigger en cada merge a main:

```bash
gsutil -m rsync -r -d ./pages gs://dea-keystone-corpus-dev/pages/
```

Keystone lee del bucket al arrancar (o vía `kdb_ingest` para ingestión incremental).

---

### 4. Cloud Run — Lodge

| Campo | Dev | QA |
|---|---|---|
| Service name | `lodge` | `lodge` |
| Image | `us-central1-docker.pkg.dev/dea-cornerstone-prj-dev/deagentic-images/lodge:latest` | `…/lodge:{tag}` |
| Region | `us-central1` | `us-central1` |
| Ingress | All (público, auth via GitHub OAuth) | All |
| Min instances | 0 (cold start OK en dev) | 1 |
| Max instances | 3 | 5 |
| Memory | 512 Mi | 1 Gi |
| CPU | 1 | 2 |
| Timeout | 60s | 60s |
| Concurrency | 80 | 80 |
| Cloud SQL | `dea-cornerstone-prj-dev:us-central1:lodge-db-dev` | `…:lodge-db-qa` |
| Port | 8000 | 8000 |

**Variables de entorno** (via Secret Manager):

```
DATABASE_URL          → sm://lodge-db-url         (postgresql://user:pass@/db?host=/cloudsql/...)
GITHUB_CLIENT_ID      → sm://lodge-github-client-id
GITHUB_CLIENT_SECRET  → sm://lodge-github-client-secret
SECRET_KEY            → sm://lodge-secret-key
ENVIRONMENT           → dev | qa
LOG_LEVEL             → DEBUG | INFO
```

---

### 5. Cloud Run — Keystone

| Campo | Dev | QA |
|---|---|---|
| Service name | `keystone` | `keystone` |
| Image | `us-central1-docker.pkg.dev/dea-keystone-prj-dev/deagentic-images/keystone:latest` | `…/keystone:{tag}` |
| Region | `us-central1` | `us-central1` |
| Ingress | All (MCP sobre HTTP, auth via scope en cada request) | All |
| Min instances | 0 | 1 |
| Max instances | 3 | 5 |
| Memory | 2 Gi (índice BM25 en memoria) | 4 Gi |
| CPU | 2 | 4 |
| Timeout | 300s (ingestión puede ser lenta) | 300s |
| Concurrency | 10 (I/O + Gemini API bound) | 20 |
| Port | 8080 | 8080 |

> **Memoria:** El índice BM25 + grafo WikiLinks viven en RAM. El tamaño del corpus `deacero-context` determina el piso de memoria. Revisar en dev y ajustar antes de QA.

**Variables de entorno** (via Secret Manager):

```
CORPUS_BUCKET         → sm://keystone-corpus-bucket     (dea-keystone-corpus-dev)
GOOGLE_PROJECT_ID     → dea-keystone-prj-dev
GEMINI_MODEL          → text-embedding-004
ENVIRONMENT           → dev | qa
LOG_LEVEL             → DEBUG | INFO
```

**Nota:** Keystone usa las credenciales de la Service Account del Cloud Run para acceder a Vertex AI (Gemini) y GCS — no necesita API key separada si el SA tiene los roles correctos.

---

### 6. Service Accounts

Principio de mínimo privilegio. Un SA por servicio por proyecto.

#### Lodge SA (`lodge-sa@dea-cornerstone-prj-dev.iam.gserviceaccount.com`)

| Rol | Recurso | Propósito |
|---|---|---|
| `roles/cloudsql.client` | Cloud SQL instance | Conexión via Auth Proxy |
| `roles/secretmanager.secretAccessor` | Secrets de Lodge | Leer credenciales |
| `roles/run.invoker` | Cloud Run services (si Lodge invoca otros CR) | Llamadas inter-servicio |
| `roles/logging.logWriter` | Proyecto | Escribir logs estructurados |
| `roles/monitoring.metricWriter` | Proyecto | Emitir métricas custom |

#### Keystone SA (`keystone-sa@dea-keystone-prj-dev.iam.gserviceaccount.com`)

| Rol | Recurso | Propósito |
|---|---|---|
| `roles/storage.objectViewer` | Bucket `dea-keystone-corpus-dev` | Leer corpus .md |
| `roles/storage.objectCreator` | Bucket `dea-keystone-corpus-dev` | `kdb_ingest` escribe nuevas páginas |
| `roles/aiplatform.user` | Proyecto | Invocar Gemini text-embedding-004 |
| `roles/secretmanager.secretAccessor` | Secrets de Keystone | Leer configuración |
| `roles/logging.logWriter` | Proyecto | Logs |
| `roles/monitoring.metricWriter` | Proyecto | Métricas |

#### Cloud Build SA (por proyecto)

| Rol | Recurso | Propósito |
|---|---|---|
| `roles/artifactregistry.writer` | Registry del proyecto | Push de imágenes |
| `roles/run.developer` | Cloud Run services | Deploy de nuevas revisiones |
| `roles/iam.serviceAccountUser` | Lodge/Keystone SA | Asociar SA al Cloud Run en deploy |
| `roles/secretmanager.secretAccessor` | Secrets necesarios en build | Variables de tiempo de build |

---

### 7. Secret Manager — inventario de secrets

Naming convention: `{servicio}-{clave}-{env}` en el proyecto correspondiente.

#### Cornerstone projects (Lodge)

```
lodge-db-url-dev                   ← postgresql://lodge_dev:...@/lodge_dev?host=/cloudsql/...
lodge-db-url-qa                    ← (misma estructura, distintas creds)
lodge-github-client-id-dev         ← OAuth App Dev
lodge-github-client-id-qa          ← OAuth App QA
lodge-github-client-secret-dev
lodge-github-client-secret-qa
lodge-secret-key-dev               ← 32 bytes random (JWT signing)
lodge-secret-key-qa
```

#### Keystone projects

```
keystone-corpus-bucket-dev         ← dea-keystone-corpus-dev
keystone-corpus-bucket-qa          ← dea-keystone-corpus-qa
```

---

### 8. Cloud Build — triggers CI/CD

**Trigger: Lodge (cornerstone projects)**

```yaml
# cloudbuild-lodge-dev.yaml (en grupodeacero/lodge)
steps:
  - name: 'gcr.io/cloud-builders/docker'
    args: ['build', '-t', '$_IMAGE_TAG', '.']
  - name: 'gcr.io/cloud-builders/docker'
    args: ['push', '$_IMAGE_TAG']
  - name: 'gcr.io/google.com/cloudsdktool/cloud-sdk'
    args:
      - run
      - deploy
      - lodge
      - --image=$_IMAGE_TAG
      - --region=us-central1
      - --project=dea-cornerstone-prj-dev
      - --service-account=lodge-sa@dea-cornerstone-prj-dev.iam.gserviceaccount.com
      - --add-cloudsql-instances=dea-cornerstone-prj-dev:us-central1:lodge-db-dev
      - --set-secrets=DATABASE_URL=lodge-db-url-dev:latest,...

substitutions:
  _IMAGE_TAG: us-central1-docker.pkg.dev/dea-cornerstone-prj-dev/deagentic-images/lodge:$COMMIT_SHA
```

| Trigger | Repo fuente | Branch | Proyecto destino |
|---|---|---|---|
| Lodge dev | `grupodeacero/lodge` | `develop` | `dea-cornerstone-prj-dev` |
| Lodge QA | `grupodeacero/lodge` | `main` | `dea-cornerstone-prj-qa` |
| Keystone dev | `grupodeacero/keystone` | `develop` | `dea-keystone-prj-dev` |
| Keystone QA | `grupodeacero/keystone` | `main` | `dea-keystone-prj-qa` |
| Corpus dev | `grupodeacero/deacero-context` | `develop` | `dea-keystone-prj-dev` (sync a GCS) |
| Corpus QA | `grupodeacero/deacero-context` | `main` | `dea-keystone-prj-qa` (sync a GCS) |

---

## Flujo de CI/CD completo

```
PR merged a develop (grupodeacero/lodge)
         │
         ▼
Cloud Build trigger (dea-cornerstone-prj-dev)
  1. docker build → push a Artifact Registry
  2. gcloud run deploy lodge --revision-suffix=$COMMIT_SHA
  3. gcloud run traffic --to-latest (100% tráfico a nueva revisión)
  4. Smoke test: curl https://lodge-dev-*.run.app/health
         │
         ▼ (si pasa)
✅ Dev desplegado — agentes pueden probar contra lodge-dev

         │ (PR a main aprobado por TL)
         ▼
Cloud Build trigger (dea-cornerstone-prj-qa)
  1. Mismos pasos con tag semver (no :latest)
  2. Deploy con --no-traffic primero
  3. Smoke test en revisión sin tráfico
  4. Traffic migration 100% si pasa
         │
         ▼
✅ QA desplegado — CI de cornerstone-agents apunta aquí
```

---

## Networking y seguridad

### Acceso público vs privado

| Servicio | Ingress | Auth |
|---|---|---|
| Lodge API (`/api/v1/*`) | Público (all) | GitHub OAuth Device Flow — token Bearer |
| Lodge MCP (`/mcp`) | Público (all) | Mismo token Bearer (RBAC en Lodge) |
| Lodge UI (`/ui`) | Público (all) | Sesión GitHub OAuth |
| Keystone MCP (`/mcp`) | **Público** (all) | Autorización por scope en cada request |

> **Nota de seguridad (NM-04):** En el modelo actual no hay restricción a nivel de red entre servicios. Lodge y Keystone son alcanzables desde internet con credenciales válidas. Antes de conectar herramientas de sistemas OT/ICS, revisar con ciberseguridad la conveniencia de restringir el ingress a una VPC compartida.

### HTTPS

Cloud Run provee TLS automático. No se requiere configuración adicional.

### URLs esperadas post-deploy

```
Lodge Dev:     https://lodge-<hash>-uc.a.run.app  →  alias: lodge.dev.deacero-tyd.internal (si se configura Cloud DNS)
Lodge QA:      https://lodge-<hash>-uc.a.run.app  →  alias: lodge.qa.deacero-tyd.internal
Keystone Dev:  https://keystone-<hash>-uc.a.run.app
Keystone QA:   https://keystone-<hash>-uc.a.run.app
```

**Recomendación:** Configurar [Cloud Run Domain Mapping](https://cloud.google.com/run/docs/mapping-custom-domains) con un dominio controlado (`lodge-dev.deagentic.io`, etc.) para URLs estables en la configuración de los agentes.

---

## Observabilidad

Cloud Run + Cloud Logging + Cloud Monitoring proporcionan la capa base. No se requiere infraestructura adicional.

| Signal | Fuente | Destino |
|---|---|---|
| Logs estructurados (JSON) | Lodge / Keystone → stdout | Cloud Logging (automático) |
| Métricas de request | Cloud Run | Cloud Monitoring (automático) |
| Métricas custom (FinOps burn rate, events/s) | Lodge emite via `monitoring.metricWriter` | Cloud Monitoring custom metrics |
| Alertas | Cloud Monitoring | Email / PagerDuty / Slack webhook |

**Alertas mínimas a configurar:**

```
- Lodge: error rate > 1% en 5 min → alert
- Lodge: latencia P99 > 2s → alert
- Lodge: instancias = 0 (cold start forzado en QA con min-instances=1 → no debería pasar) → alert
- Keystone: memory utilization > 80% → alert (riesgo OOM)
- Keystone: error rate en kdb_ingest > 5% → alert
```

---

## Lo que NO están los proyectos GCP (gaps a resolver)

| Gap | Impacto | Acción requerida |
|---|---|---|
| Sin Artifact Registry repos creados | No se pueden pushear imágenes | `gcloud artifacts repositories create` |
| Sin Cloud SQL instances | Lodge no puede arrancar | `gcloud sql instances create` |
| Sin Cloud Storage buckets | Keystone no tiene corpus | `gcloud storage buckets create` |
| Sin Service Accounts | No hay identidades para los servicios | `gcloud iam service-accounts create` + role bindings |
| Sin secrets en Secret Manager | Variables de entorno no configuradas | `gcloud secrets create` |
| Sin Cloud Build triggers | No hay CI/CD | Configurar en Cloud Build console o via Terraform |
| Sin ADR que documente decisiones de infra | ADR-0089 cubre Lodge pero no la infra GCP | → **ADR pendiente** (ver abajo) |
| Sin Lodge project separado | Lodge corre en "cornerstone" projects — correcto por diseño, pero no documentado | Documentar en ADR |

---

## Secuencia de bootstrap (orden de ejecución)

```
1. Crear Artifact Registry repos (todos los proyectos) — sin dependencias
2. Crear Service Accounts + role bindings (todos los proyectos) — sin dependencias
3. Crear Cloud SQL instances (cornerstone projects) — puede tardar 5-10 min
4. Crear Cloud Storage buckets (keystone projects) — sin dependencias
5. Crear secrets en Secret Manager — requiere que Cloud SQL esté up (para connection string)
6. Build y push imágenes Docker — requiere Artifact Registry + Dockerfile en repos
7. Configurar Cloud Build triggers — requiere repos listos y SAs con permisos
8. Deploy Cloud Run (dev primero) — requiere imagen en registry + secrets + Cloud SQL up
9. Sync deacero-context → GCS (keystone corpus) — requiere bucket + repo accesible
10. Smoke tests — requiere servicios en ejecución
11. Configurar alertas en Cloud Monitoring — post-deploy
```

---

## ADR pendiente

Esta infraestructura requiere un ADR que documente:

- **Decisión de separación de proyectos GCP por servicio** (cornerstone vs keystone) en lugar de un único proyecto
- **Elección de Artifact Registry sobre Container Registry** (deprecado)
- **Modelo de CI/CD** (Cloud Build vs GitHub Actions vs Cloud Deploy)
- **Política de min-instances** (tradeoff costo vs cold start en QA)

Propuesta: **ADR-0108 — GCP Infrastructure Design for Stoneworks Ecosystem**

---

## Recursos relacionados

- [ADR-0089 — Lodge Platform Server](../adr/ADR-0089-lodge-platform-server.md) <!-- [skip-adr] path fix only -->
- [pre_mortem_2026_05_23.md](../pre_mortem_2026_05_23.md) — NM-01 (Lodge SPOF), NM-02 (MCP catalog), NM-03 (Keystone resilience)
- [how_it_works.md](../how_it_works.md) — overview del ecosistema
- GitHub Project: [Stoneworks — Pre-Mortem Resolutions](https://github.com/orgs/grupodeacero/projects/3)
