# Architecture

## Purpose

HMBridge exposes external devices to RaspberryMatic/HomeMatic while keeping protocol-specific logic outside the Homematic-facing core.

```text
External devices
 MQTT | HTTP | Modbus | other transports
                 |
                 v
+------------------------------------------+
|                 HMBridge                 |
|                                          |
|  Transport adapters <-> Device plugins   |
|                         |                |
|                         v                |
|             Canonical device model       |
|        Device -> Channel -> Datapoint     |
|                         |                |
|                         v                |
|              Homematic XML-RPC           |
+------------------------------------------+
                 |
                 v
          RaspberryMatic / ReGa
```

## Layers

### Transport adapters

Transport adapters own connections and message delivery. MQTT is the first transport. Adapters must not know Homematic device details.

### Device plugins

Plugins translate between an external protocol and HMBridge's canonical device model. A Shelly Dimmer Gen3 plugin, for example, converts `brightness` from `0..100` to Homematic `LEVEL` in `0.0..1.0` and generates the external command payload.

### Canonical device model

The core model will contain:

- Device: identity, model, availability and metadata
- Channel: functional grouping such as dimmer, switch or sensor
- Datapoint: typed value, access rights and metadata

This model is independent from MQTT and from individual vendors.

### Homematic XML-RPC adapter

The adapter presents virtual devices and handles callbacks expected by RaspberryMatic. Phase 2 starts with a minimal virtual dimmer and expands only when observed behavior requires it.

## Event flow

External update:

```text
MQTT status -> plugin parse -> datapoint update -> XML-RPC event -> RaspberryMatic
```

Homematic command:

```text
RaspberryMatic setValue -> datapoint command -> plugin encode -> MQTT publish
```

## State ownership

The external device remains the authoritative source for physical state. Commands create a pending desired state, but confirmed state is updated from device feedback. This avoids reporting a successful change when the device is offline or rejects the command.

## Concurrency

The service uses one `asyncio` event loop. Blocking protocol libraries must be isolated in threads or replaced with asynchronous implementations.

## Configuration

Configuration is YAML, validated at startup and may reference environment variables for credentials. Future schema changes must provide clear errors and should preserve backward compatibility.

## Plugin boundary

Plugins may:

- register devices and datapoints;
- subscribe to transport messages;
- publish commands through transport interfaces;
- report availability and state.

Plugins must not:

- access RaspberryMatic directly;
- create independent event loops;
- log credentials or unredacted private payloads;
- depend on another vendor plugin.

## Reliability goals

- reconnect without process restart;
- reject invalid configuration before opening connections;
- isolate plugin failures from the core where practical;
- preserve stable device addresses across restarts;
- provide deterministic tests for payload conversion.
