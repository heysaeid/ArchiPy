---
title: Telegram
description: API reference for the Telegram Bot API adapter ports and adapters.
---

# Telegram

The `telegram` adapter integrates with the Telegram Bot API for bot messaging, updates, webhooks, callback queries,
and file downloads.

## Ports

Abstract port interface defining the Telegram Bot API contract.

::: archipy.adapters.telegram.ports
    options:
      show_root_toc_entry: false
      heading_level: 3

## Adapters

Concrete Telegram Bot API adapter backed by **httpx2** with typed DTOs and ArchiPy error mapping.

::: archipy.adapters.telegram.adapters
    options:
      show_root_toc_entry: false
      heading_level: 3

## Models

Typed Bot API response objects used by the Telegram adapter.

::: archipy.models.dtos.telegram
    options:
      show_root_toc_entry: false
      heading_level: 3
