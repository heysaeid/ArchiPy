---
title: Bale Messenger
description: API reference for the Bale Messenger Bot API adapter.
---

# Bale Messenger

The `bale` adapter implements the [Bale Bot API](https://docs.bale.ai/) with synchronous and asynchronous clients.
Requests and responses are typed with Pydantic DTOs, and Bale failures are converted to ArchiPy domain errors.

## Ports

Abstract contract for the Bale Bot API adapter.

::: archipy.adapters.bale.ports
options:
show_root_toc_entry: false
heading_level: 3

## Adapters

Concrete synchronous and asynchronous Bale Bot API clients.

::: archipy.adapters.bale.adapters
options:
show_root_toc_entry: false
heading_level: 3

## Models

Request and response DTOs used by the adapter.

::: archipy.models.dtos.bale_dtos
options:
show_root_toc_entry: false
heading_level: 3
