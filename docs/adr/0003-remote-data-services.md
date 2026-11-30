# ADR 0003: Remote data services

Status: Accepted direction; implementation provisional

## Context
Host RAM is small relative to useful data sets. FujiNet offers ESP32 processing and SD storage.

## Decision
Use FujiNet for remote relational data access with SQLite as the intended engine, plus Redis-like key/value operations. Support ActiveRecord-inspired query syntax and appropriately sized transfers. Do not require PostgreSQL or MariaDB on the peripheral.

## Consequences
The host runtime needs transport and streaming abstractions. The protocol should be reusable across host platforms. N: integration, query encoding, notification signaling and SQLite feasibility must be validated. The exact syntax and storage implementation are not frozen. Prefer optional services so local-only applications remain possible.
