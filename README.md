# WhatsApp Marketing & Customer Engagement Automation System

A multi-business WhatsApp marketing and customer engagement platform built on
the **Frappe Framework** (version-16), using the **WhatsApp Business Cloud API**.

## Overview

The platform lets businesses:

- Manage customers (Excel/CSV import, dedup, segmentation, consent).
- Create promotional advertisements and campaigns (7 campaign types).
- Send WhatsApp marketing campaigns — automatic (scheduled) or manual (button click).
- Send **birthday** and **wedding anniversary** wishes with unique coupons.
- Schedule campaigns with delivery tracking, webhooks, and safe retries.

It is designed as a **multi-business SaaS tenant model**: each `Business Profile`
is the tenant root, and every business-scoped record is strictly isolated per
business.

> Architecturally distinct from a service/support platform: no billing,
> invoicing, or subcontracting. ERPNext is installed only for optional
> coupon-redemption hooks.

## Installation

```bash
cd $PATH_TO_YOUR_BENCH
bench get-app https://github.com/your-org/whatsapp_marketing --branch version-16
bench --site your-site install-app whatsapp_marketing
```

## Modules / DocTypes

| Module | DocTypes |
| --- | --- |
| Business Management | Business Profile, Business Profile User |
| Customer Management | Customer Contact, Customer Category, Customer Communication Consent, Customer Occasion |
| WhatsApp Integration | WhatsApp Configuration, WhatsApp Template, WhatsApp Template Button |
| Campaign Management | Marketing Campaign, Campaign Log, Occasion Campaign |
| Offers & Coupons | Occasion Offer, Occasion Offer Product, Occasion Offer Category, Marketing Coupon |
| Messaging | Message Queue |
| Analytics & Audit | Audit Log |

## Reports

Standard query reports (business-scoped):

- Customer Summary
- Message Delivery Summary
- Campaign Performance
- Occasion Campaign Performance
- Coupon Summary
- WhatsApp Template Usage
- Occasion Activity
- Consent Audit

## Key Services

- `services/customer_import.py` — Excel/CSV customer import + dedup.
- `services/occasion_engine.py` — birthday/anniversary eligibility engine.
- `services/message_processor.py` — message processing, delivery rollup, wamid.
- `services/whatsapp_client.py` — WhatsApp Cloud API client (real).
- `services/campaign_service.py` — marketing campaign send (auto/manual).
- `services/occasion_campaign_service.py` — occasion campaign send (auto/manual).
- `services/coupon_generator.py` — unique coupon generation.
- `services/erpnext_integration.py` — optional ERPNext coupon hooks.
- `services/queue_maintenance.py` — stall recovery + retry sweep.
- `services/permissions.py` — strict business-level data isolation.
- `services/security.py` — API security, rate limiting, audit, validation.

## API Endpoints (whitelisted)

- `POST /api/method/whatsapp_marketing.api.campaign.preview` — campaign preview.
- `POST /api/method/whatsapp_marketing.api.campaign.send` — send (requires `confirm=True` for Manual).
- `POST /api/method/whatsapp_marketing.api.occasion_campaign.preview` — occasion preview.
- `POST /api/method/whatsapp_marketing.api.occasion_campaign.send` — occasion send (confirm-gated).
- `POST /api/method/whatsapp_marketing.api.occasion_campaign.progress` — sending progress.
- `GET/POST /api/method/whatsapp_marketing.api.webhook` — WhatsApp delivery webhook (signature-verified).

## Sending Mode Guarantee

**Manual mode never sends before an explicit button click + confirmation.**
Enforced in two layers:

1. `api/campaign.send` requires `confirm=True` for `sending_mode="Manual"`.
2. The scheduler only fires campaigns with `sending_mode="Automatic"`.

## Development

```bash
cd apps/whatsapp_marketing
pre-commit install
```

Pre-commit uses ruff, eslint, prettier, and pyupgrade.

## License

MIT
