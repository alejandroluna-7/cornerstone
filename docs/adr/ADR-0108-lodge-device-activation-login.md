# ADR-0108 — Lodge Device Activation Login (FM-13 AC-4)

| Campo        | Valor                                                   |
|--------------|---------------------------------------------------------|
| **Estado**   | Aceptado                                                |
| **Fecha**    | 2026-05-27                                              |
| **Autor**    | Juan Jose Alban Ortiz                                   |
| **Contexto** | FM-13 — `cornerstone login` como flujo real de identidad |

---

## Contexto

`cornerstone login` tenía un placeholder marcado con `# Placeholder: when CS Server
(#334) is built`. El flujo caía en `getpass()` sin ningún proveedor de identidad real.

Lodge (ADR-0007 del repo Lodge) implementa un Device Activation Flow sobre Google
OIDC. Este ADR formaliza los cambios en el cliente CLI que consumen esa API.

---

## Decisión

Reemplazar el placeholder en `cornerstone/domain/login.py::run_login()` con el
flujo completo de Device Activation:

```
1. POST <lodge>/api/v1/auth/device/request
   → recibe {device_code, user_code, verification_uri, expires_in, interval}

2. CLI imprime user_code y verification_uri al usuario.
   Si no es --no-browser, abre el browser automáticamente.

3. CLI hace polling en POST <lodge>/api/v1/auth/device/token
   cada `interval` segundos, máximo `expires_in` segundos.

4. Cuando el servidor responde {token, email}, CLI guarda las credenciales
   en ~/.cornerstone/credentials con chmod 600.
```

### Flujo --no-browser

Sin browser, el CLI solo imprime el `user_code` y la `verification_uri` para
que el usuario los use manualmente. El polling continúa igual.

---

## Cambios en `domain/login.py`

- `run_device_flow(server_url, no_browser)` — orquesta los 4 pasos
- `_request_device_code(server_url)` — llama `POST /api/v1/auth/device/request`
- `_poll_device_token(server_url, device_code, interval, expires_in)` — polling
- Dependencia nueva: `httpx` (ya es dependencia de Lodge; en Cornerstone ya disponible)

---

## Manejo de errores

| Condición | Comportamiento |
|-----------|----------------|
| Lodge no alcanzable | `ConnectionError` → mensaje de error amigable, return 1 |
| Timeout de polling (>expires_in) | Mensaje "session expired", return 1 |
| `--no-browser` en terminal sin TTY | Solo imprime el código; sin `webbrowser.open` |
| Lodge devuelve error 4xx/5xx | Mensaje con el `detail` de Lodge, return 1 |

---

## Alternativas descartadas

- **Mantener getpass**: No verifica identidad. Sustituido.
- **OAuth directo en el CLI**: Requiere que el CLI maneje tokens de Google.
  El patrón Lodge-as-proxy es más seguro (CLI solo ve tokens opacos de Lodge).
