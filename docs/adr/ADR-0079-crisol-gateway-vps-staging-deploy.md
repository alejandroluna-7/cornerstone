# ADR-0064: crisol-gateway — VPS Staging via rsync + Docker Compose

- **Status:** Accepted
- **Date:** 2026-05-13
- **Deciders:** jalban@deacero.ai
- **Repo afectado:** `deagentic/crisol-gateway`

## Contexto

`crisol-gateway` (Pomerium + AgentGateway) corre en producción sobre GCP Cloud Run. Se necesita un entorno de prueba donde validar cambios de configuración del gateway y la integración con Keystone (KDB) antes de promover a producción.

El VPS `vps.kronosb.com` (Ubuntu 24.04, 187.124.66.190) ya está operativo con Docker, Caddy como reverse proxy con TLS automático (Let's Encrypt), y la red bridge `keter-biotech_alewin_net` compartida entre todos los servicios.

La meta es un pipeline CI/CD que despliegue automáticamente la rama `staging` de `crisol-gateway` al VPS en cada push.

## Decisión

Usar **rsync + `docker compose up --build -d`** vía GitHub Actions disparado por push a `staging`.

Estructura en el repo:

```
deploy/vps/
  docker-compose.yml          # agentgateway + mock-backend
  agentgateway-config.yaml    # config sin auth (entorno de prueba)
  mock-backend/
    Dockerfile
    server.py                 # MCP Streamable HTTP stdlib, sin deps externas
```

- Los archivos se sincronizan a `/docker/crisol-gateway/` en el VPS vía rsync.
- Ambos contenedores se unen a `keter-biotech_alewin_net` para que Caddy pueda rutear `mcp.kronosb.com → agentgateway:8080`.
- El backend inicial es un mock MCP (Python stdlib). Cuando Keystone esté desplegado, se agrega una ruta `/keystone` apuntando a `keystone:8000`.
- Sin Pomerium ni autenticación JWT en staging — el entorno es interno/prueba.
- Deploy key dedicada (`crisol-gateway-vps-deploy`, ed25519) separada de la llave personal.

## Alternativas consideradas

| Alternativa | Razón de rechazo |
|-------------|-----------------|
| Segundo Cloud Run en GCP | Costo y complejidad para un entorno de prueba |
| k3s / Kubernetes en VPS | Sobredimensionado para 2 servicios en un nodo |
| Replicar Pomerium en staging | Fuera de alcance para validar el pipeline; se agrega en fase posterior |
| Push de imagen a registry (GHCR/Artifact Registry) | Añade paso de build en CI runner; el build en VPS es más simple para esta escala |

## Consecuencias

- **Bien:** Despliegue < 30 s, sin infraestructura adicional, config versionada en el mismo repo que producción.
- **Bien:** `deploy/vps/agentgateway-config.yaml` y `agentgateway/config.yaml` viven juntos — la diferencia entre staging y prod es visible directamente.
- **Trade-off:** Sin auth en el endpoint staging (`mcp.kronosb.com`). Mitigado: el firewall de Hostinger no expone puertos de contenedores directamente; Caddy hace la terminación TLS y es el único punto de entrada.
- **Trade-off:** El build ocurre en el VPS (no en el runner de CI). Aceptable porque `mock-backend` es Alpine + stdlib Python — el build tarda < 5 s.
- **Futuro:** Cuando Keystone esté desplegado, editar `deploy/vps/agentgateway-config.yaml` y `docker-compose.yml` para agregar la ruta y el servicio Keystone.
