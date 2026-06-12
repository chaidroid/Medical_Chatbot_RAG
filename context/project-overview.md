# Market Scanner

## Overview

This system is for all clients willing to use a normalized data stream with HTTP2 and WSS. All vendors and its data will be normalized, and this system only supports market feed, no interactive/order management. Vendors include but not limited to Dhan, Fyers, Yahoo Finance, XTS.

## Goals

1. Users will get market data with lowest latency (vendor to api) normalized to UTC RFC 3339.

## Core User Flow

1. Users will use the apis and websockets with no auth.

## Features

1. Lightweight, keyless blob of market data. Supported formats ohlc/1min

### [Feature Category Two]

- [Feature description]
- [Feature description]

## Scope

### In Scope

- Market data api of Dhan

### Out of Scope

- API gateway for now, websockets later

## Success Criteria

1. The requested market data will arrive non null, and be useful for the clients