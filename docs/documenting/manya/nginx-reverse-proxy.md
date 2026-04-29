# Nginx Gateway & Reverse Proxy Configuration

## 🌐 Role of the Gateway
The Nginx Gateway acts as the single entry point (port 80) for the Issue Tracker application. It eliminates CORS issues and hides the internal network structure of our services.

---

## 🛠️ Routing Configuration

| Path | Destination | Purpose |
| :--- | :--- | :--- |
| `/` | `http://frontend:3000` | Serves the React/Vite application |
| `/api/` | `http://backend:8000` | Routes API calls to the FastAPI Gateway |
| `/ws/` | `http://frontend:3000` | Supports Vite Hot Module Replacement (HMR) |

---

## 🔒 Security & Headers
The gateway is configured to forward the following headers to ensure microservices can identify the real client:
- `Host`: Original host requested by the user.
- `X-Real-IP`: Client's actual IP address.
- `X-Forwarded-For`: Chain of proxy IPs.
- `X-Forwarded-Proto`: Original protocol (HTTP/HTTPS).

---

## 🚀 Deployment (Docker)
The gateway is containerized for consistent deployment:
- **Dockerfile**: Based on `nginx:alpine` for minimal footprint.
- **Compose**: Integrated into the root `docker-compose.yml`.

---

## 🔄 WebSocket Support
Configured with `Upgrade` and `Connection` headers to allow persistent two-way channels, essential for Vite HMR and future real-time notification features.

---
*Last updated: April 29, 2026 by Antigravity*
