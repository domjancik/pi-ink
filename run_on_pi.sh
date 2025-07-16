#!/bin/bash

# Quick script to run the current application on Raspberry Pi
# Assumes the file is already deployed

PI_HOST="pi@192.168.1.188"
PI_PASSWORD="securityrisk"
REMOTE_EXAMPLES_DIR="Touch_e-Paper_Code/python/examples"
LOCAL_FILE="ticketing_system.py"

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
