#!/bin/sh

LOG_FILE="/var/log/hmbridge.log"

echo "$(date '+%Y-%m-%d %H:%M:%S') HMBridge smoke service started" >> "$LOG_FILE"

while true; do
    sleep 3600
done