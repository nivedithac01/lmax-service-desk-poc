# LMAX Service Desk Operations Simulator

A Python simulation of a fintech service desk environment, modelling the operational workflows of a Service Desk Engineer at an institutional FX/crypto exchange.

## Overview

This project demonstrates the technical capabilities required for a Service Desk Engineer role at LMAX Group — covering 1st and 2nd line incident management, Active Directory and Entra ID user lifecycle, Icinga-style monitoring alert triage, ITSM knowledge base management, and SLA compliance tracking in a trading floor environment.

## Modules

| Module | What it models |
|--------|---------------|
| `models.py` | Core data structures — tickets, AD users, network diagnostics, monitoring alerts, KB articles |
| `service_desk.py` | Incident management — triage, SLA enforcement, escalation, priority queue |
| `identity_management.py` | Active Directory / Entra ID / M365 user lifecycle — provisioning, offboarding, access review |
| `monitoring.py` | Icinga-style alert management — trading system alerts, network health checks |
| `knowledge_base.py` | ITSM knowledge base — runbook search, gap analysis, usefulness tracking |

## Tech Stack

- Python 3.10+
- pytest for test coverage

## Running Tests

```bash
pip install pytest
pytest
```

## Test Coverage

```
tests/test_models.py         — 40 tests
tests/test_service_desk.py   — 35 tests
tests/test_identity.py       — 30 tests
tests/test_monitoring.py     — 25 tests
tests/test_knowledge_base.py — 28 tests
```

## Scenarios Modelled

- **Trading floor incidents**: P1 trading gateway outage, Icinga CRITICAL alerts, market data feed disconnection
- **Identity management**: New joiner provisioning, leaver offboarding, AD password reset, Intune enrolment, access review
- **Network diagnostics**: VPN connectivity issues, DNS/DHCP troubleshooting, LAN health checks
- **ITSM workflow**: Priority-based triaging, SLA breach detection, escalation to Infrastructure/Platform teams
- **Knowledge management**: Runbook search, coverage gap identification, article usefulness scoring

## Relevance to LMAX Group

This simulator covers the full support stack described in the LMAX Service Desk Engineer JD — from trading system alert triage via Icinga, through M365/Active Directory/Entra ID identity operations, to structured ITSM incident lifecycle management in a regulated, ultra-low-latency fintech environment.
