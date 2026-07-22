# Roadmap

The roadmap is directional. Milestones may be split when testing reveals additional protocol requirements.

## 0.1 — Foundation

- Python package and command-line entry point
- YAML configuration and logging
- asynchronous MQTT transport
- tests, linting and continuous integration
- project governance and documentation

## 0.2 — Homematic core

- canonical Device, Channel and Datapoint model
- minimal XML-RPC server
- stable virtual device addresses
- callback registration and event delivery
- one in-memory virtual dimmer

## 0.3 — Shelly Dimmer Gen3

- parse generic Shelly status payloads
- publish switch and brightness commands
- map `brightness 0..100` to `LEVEL 0.0..1.0`
- online/offline handling
- integration tests with recorded payloads

## 0.4 — Generic MQTT devices

- configurable switch, dimmer and numeric sensor
- JSON-path-like value extraction
- command templates with validation
- retained-state and reconnect behavior

## 0.5 — Web interface

- status overview and logs
- device and plugin configuration
- MQTT topic inspection
- backup and restore of configuration

## 0.6 — RaspberryMatic add-on

- add-on package and lifecycle scripts
- persistent configuration and logs
- WebUI entry point
- upgrade and rollback strategy

## 1.0 — Stable release

- documented plugin API
- migration guarantees for configuration
- supported installation paths
- release artifacts and complete user documentation
