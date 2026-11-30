---
title: Rubika
description: API reference for the Rubika messaging bot adapter.
---

# Rubika

The Rubika adapter implements the official [Rubika Bot API](https://rubika.ir/botapi) with a synchronous client and an
asynchronous client. Requests and responses are typed DTOs; transport failures are mapped to ArchiPy errors.

## Ports

Abstract contracts for synchronous and asynchronous Rubika bot clients.

::: archipy.adapters.rubika.ports
options:
show_root_toc_entry: false
heading_level: 3

## Adapters

Concrete `httpx2`-backed implementations. The bot token is read from `RUBIKA__TOKEN` and never logged.

::: archipy.adapters.rubika.adapters
options:
show_root_toc_entry: false
heading_level: 3

## Models

Typed request and response DTOs used by the Rubika adapter.

::: archipy.models.dtos.rubika
options:
show_root_toc_entry: false
heading_level: 3

## Webhooks

Helpers that validate and parse `receiveUpdate` and `receiveInlineMessage` bodies.

::: archipy.adapters.rubika.webhooks
options:
show_root_toc_entry: false
heading_level: 3
