# Smart Inventory & Order Management Platform

A DevSecOps project demonstrating the design, development, deployment, security, and monitoring of a containerized inventory and order management application on a local Kubernetes environment.

## Project Overview

The platform provides inventory and order management capabilities through a Python Flask application backed by PostgreSQL.

The project demonstrates an end-to-end DevSecOps workflow, including automated testing, containerization, security scanning, GitOps deployment, and observability.

## Technology Stack

| Area | Technology |
|---|---|
| Backend | Python 3.12, Flask |
| Database | PostgreSQL 16 |
| Containers | Docker, Docker Compose |
| Container Registry | GitHub Container Registry (GHCR) |
| Orchestration | Kubernetes (Kind) |
| Package Management | Helm |
| Ingress | Traefik |
| CI/CD | GitHub Actions |
| GitOps | Argo CD |
| Infrastructure as Code | Terraform |
| Code Quality | Ruff, SonarQube Community Build |
| Testing | Pytest |
| Security | Trivy, Checkov, Kubescape, OWASP ZAP |
| Monitoring | Prometheus, Grafana |
| Logging | Loki, Grafana Alloy |
| Project Management | Trello |

## Architecture

The application uses a Flask backend connected to PostgreSQL. Docker packages the application, while Kubernetes (Kind) provides the local deployment environment.

GitHub Actions handles testing, security checks, image building, and publishing to GHCR. Argo CD continuously reconciles Kubernetes resources using Helm charts stored in Git.

Prometheus and Grafana provide monitoring, while Loki and Grafana Alloy support centralized logging.

## Repository Structure

```text
smart-inventory-devsecops/
├── .github/workflows/
├── app/
│   ├── src/
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
├── database/migrations/
├── helm/smart-inventory/
├── infrastructure/terraform/
├── kubernetes/
│   ├── kind/
│   └── argocd/
├── monitoring/
│   ├── prometheus/
│   ├── grafana/
│   └── loki/
├── security/
│   ├── trivy/
│   ├── checkov/
│   └── zap/
├── scripts/
├── docs/
├── docker-compose.yml
└── README.md






## Team Organization

The project is developed by a six-person team over two weeks.

| Member | Responsibility |
|---|---|
| Member 1 | Flask application development |
| Member 2 | PostgreSQL and database integration |
| Member 3 | Kubernetes, Kind and Helm |
| Member 4 | CI/CD, GitHub Actions and Argo CD |
| Member 5 | DevSecOps security and vulnerability scanning |
| Member 6 | Infrastructure, monitoring, logging and documentation |

Trello is used to coordinate tasks, ownership, deadlines, dependencies, and progress.
