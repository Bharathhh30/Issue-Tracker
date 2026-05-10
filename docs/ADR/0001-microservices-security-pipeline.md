# Architecture Decision Record 0001: Enterprise Issue Tracking System

## 1. Status
**Status**: Accepted  
**Date**: 2026-05-08  
**Owner**: Manya Gupta  
**Scope**: Core System Architecture & Security Posture

---

## 2. Abstract
This document outlines the architectural blueprint for the Issue Tracker platform. The system is designed as a **decentralized microservices architecture** leveraging a **Hybrid Cloud** strategy (AWS for core backend services, Vercel for the frontend edge). The core focus is on **Security-by-Design**, high performance via asynchronous Python, and automated DevSecOps audits.

---

## 3. System Architecture

### 3.1 Logical View
The system follows the **API Gateway Pattern** to decouple the frontend from internal microservices.

```mermaid
graph TD
    User((User)) -->|HTTPS| Frontend[Vite + React Edge]
    Frontend -->|API Requests| Gateway[FastAPI Gateway]
    
    subgraph "Internal Network (Private)"
        Gateway -->|gRPC/HTTP| Auth[Auth Service]
        Gateway -->|gRPC/HTTP| Project[Project Service]
        
        Auth -->|Read/Write| AuthDB[(PostgreSQL)]
        Auth -->|Cache/MFA| Redis[(Redis)]
        
        Project -->|Read/Write| ProjectDB[(PostgreSQL)]
    end
    
    subgraph "Security Layer"
        Audit[Pip-Audit / NPM Audit]
        SAST[Bandit / Biome]
        Secrets[TruffleHog]
    end
```

---

## 4. Technology Stack Justification

### 4.1 Frontend: React + Vite + TanStack Query
- **Decision**: Use Vite for build-time performance and TanStack Query for state management.
- **Rationale**: 
    - **Optimistic Updates**: Essential for a "real-time" feel in issue management.
    - **Caching**: Automated invalidation of stale project data reduces backend load.

### 4.2 Backend: FastAPI (Python 3.12)
- **Decision**: Asynchronous Python microservices.
- **Rationale**: 
    - **Concurrency**: FastAPI handles thousands of concurrent requests with low latency.
    - **Pydantic V2**: Native type validation ensures zero "bad data" reaches the database.

### 4.3 Security: RS256 Asymmetric JWT
- **Decision**: Signed JWTs using RSA-256 (Public/Private Key pair).
- **Rationale**: 
    - **Decentralization**: Microservices can verify tokens using the **Public Key** without querying the Auth Service on every request.
    - **Revocation**: MFA (TOTP) is enforced at the Gateway level to protect sensitive endpoints.

---

## 5. Security & DevSecOps Strategy

The project implements a **"Shift Left"** security strategy, where vulnerability scanning happens at the commit level.

| Tool | Purpose | Impact |
| :--- | :--- | :--- |
| **Bandit** | Python SAST | Prevents SQL Injection, Command Injection, and insecure crypto. |
| **Pip-Audit** | SCA (Dependencies) | Blocks deployment if vulnerable libraries are detected. |
| **TruffleHog** | Secret Scanning | Scans git history for leaked AWS/Database credentials. |
| **Trivy** | OS/FS Audit | Scans Docker layers and filesystem for misconfigurations. |

---

## 6. Infrastructure & Deployment

### 6.1 Containerization
- **Standard**: OCI-compliant Docker images.
- **Optimization**: Multi-stage builds to keep production images < 100MB.

### 6.2 Deployment Model
- **Platform**: AWS ECS (Fargate) for the backend to eliminate server management overhead.
- **Database**: Managed RDS (PostgreSQL) with automated backups and encryption-at-rest.

---

## 7. Consequences & Trade-offs

### 7.1 Advantages
- **Independence**: Teams can update the `Project Service` without touching `Auth`.
- **Auditability**: Every change is scanned by 4+ security tools.
- **Speed**: Vite + FastAPI provides the fastest development-to-production feedback loop.

### 7.2 Challenges
- **Complexity**: Managing distributed transactions (mitigated by using local transactions within services).
- **Overhead**: CI pipelines take slightly longer due to high security rigor.

---

## 8. References
- *Twelve-Factor App Methodology*
- *OWASP Top 10 API Security Risks*
- *FastAPI Best Practices (2024)*
