#!/bin/bash

# Quick script to run the current application on Raspberry Pi
# Assumes the file is already deployed

# Load configuration
CONFIG_FILE="pi_config.json"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Check if config file exists
if [ ! -f "$SCRIPT_DIR/$CONFIG_FILE" ]; then
    echo "❌ Error: Configuration file $CONFIG_FILE not found in $SCRIPT_DIR"
    echo "Please ensure the pi_config.json file exists"
    exit 1
fi

# Extract configuration using jq (install with: brew install jq)
if ! command -v jq &> /dev/null; then
    echo "❌ Error: jq is required but not installed"
    echo "Please install jq with: brew install jq"
    exit 1
fi

# Read configuration
PI_HOST=$(jq -r '.pi_connection.host' "$SCRIPT_DIR/$CONFIG_FILE")
PI_PASSWORD=$(jq -r '.pi_connection.password' "$SCRIPT_DIR/$CONFIG_FILE")
REMOTE_EXAMPLES_DIR=$(jq -r '.pi_connection.examples_dir' "$SCRIPT_DIR/$CONFIG_FILE")
LOCAL_FILE=$(jq -r '.deployment.default_script' "$SCRIPT_DIR/$CONFIG_FILE")

echo "🎯 Running $LOCAL_FILE on Raspberry Pi..."
echo "=== OUTPUT FROM PI ==="

# Connect to Pi and run the application
expect -c "
    spawn ssh $PI_HOST
    expect \"password:\"
    send \"$PI_PASSWORD\r\"
    expect \"$ \"
    send \"cd $REMOTE_EXAMPLES_DIR\r\"
    expect \"$ \"
    send \"python3 $LOCAL_FILE\r\"
    interact
"

echo "=== END OUTPUT ==="
echo "✅ Session ended"
