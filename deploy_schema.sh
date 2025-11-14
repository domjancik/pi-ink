#!/bin/bash
#
# Quick deployment script for eink_schema.py
# 
# This script:
# 1. Installs python-osc dependency if needed
# 2. Deploys eink_schema.py to Raspberry Pi
# 3. Runs the application
#
# Usage: ./deploy_schema.sh

set -e  # Exit on error

echo "======================================"
echo "Schema Controller Deployment"
echo "======================================"
echo ""

# Load config
if [ ! -f "pi_config.json" ]; then
    echo "ERROR: pi_config.json not found"
    exit 1
fi

PI_HOST=$(jq -r '.pi_connection.host' pi_config.json)
PI_PASSWORD=$(jq -r '.pi_connection.password' pi_config.json)
EXAMPLES_DIR=$(jq -r '.pi_connection.examples_dir' pi_config.json)
SSH_OPTIONS=$(jq -r '.pi_connection.ssh_options' pi_config.json)

echo "Target: $PI_HOST"
echo "Directory: $EXAMPLES_DIR"
echo ""

# Check if file exists
if [ ! -f "eink_schema.py" ]; then
    echo "ERROR: eink_schema.py not found in current directory"
    exit 1
fi

# Install python-osc dependency on Pi
echo "Step 1: Installing python-osc dependency..."
sshpass -p "$PI_PASSWORD" ssh $SSH_OPTIONS "$PI_HOST" \
    "pip3 install --user python-osc 2>&1 | grep -v 'Requirement already satisfied' || echo 'python-osc installed'"

echo ""
echo "Step 2: Copying eink_schema.py to Pi..."
sshpass -p "$PI_PASSWORD" scp $SSH_OPTIONS eink_schema.py "$PI_HOST:$EXAMPLES_DIR/"

echo ""
echo "Step 3: Stopping any running e-ink applications..."
sshpass -p "$PI_PASSWORD" ssh $SSH_OPTIONS "$PI_HOST" \
    "pkill -f 'eink_|ticketing|epd2in13' || true"

echo ""
echo "Step 4: Starting schema controller..."
echo "Press Ctrl+C to stop"
echo ""

# Run the application
sshpass -p "$PI_PASSWORD" ssh $SSH_OPTIONS "$PI_HOST" \
    "cd $EXAMPLES_DIR && python3 eink_schema.py"
