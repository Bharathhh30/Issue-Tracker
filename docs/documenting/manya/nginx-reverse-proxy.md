# Nginx Reverse Proxy Configuration

## Overview
As part of the first user story, we have implemented a basic **Nginx Gateway**. This acts as the single entry point for the application, handling traffic routing and providing a layer of abstraction between the client and our microservices.

## Architectural Role
The Nginx server is configured as a **Reverse Proxy**. Its primary responsibilities in this stage are:

1.  **Traffic Routing**: It listens on port `80` (HTTP) and forwards requests to the appropriate service.
2.  **Frontend Integration**: All requests to the root path (`/`) are proxied to the Vite frontend development server (port `5173`).
3.  **WebSocket Support**: Configuration includes headers (`Upgrade`, `Connection`) to support Vite's Hot Module Replacement (HMR) via WebSockets.
4.  **Future Backend Routing**: A placeholder location `/api/` is established to route future backend requests to the FastAPI service (port `8000`).

## Configuration Details

### Nginx Logic
- **Listen Port**: 80
- **Frontend Proxy**: `http://frontend:5173`
- **Backend Proxy**: `http://backend:8000/`

## Benefits
- **Security**: Hide the internal network structure and port numbers of individual services.
- **Unified Entry**: Simplifies client-side configuration by using a single domain/IP for both frontend and API.
- **Scalability**: Allows us to add more microservices in the future by simply updating the Nginx configuration.

---
*Created by: Manya*
