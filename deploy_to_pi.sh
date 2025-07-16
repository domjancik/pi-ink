#!/bin/bash

# Raspberry Pi E-ink Touch Screen Application Deployment Script
# This script deploys the current Python application to the Raspberry Pi

# Configuration
PI_HOST="pi@192.168.1.188"
PI_PASSWORD="securityrisk"
REMOTE_BASE_DIR="Touch_e-Paper_Code"
REMOTE_EXAMPLES_DIR="$REMOTE_BASE_DIR/python/examples"
LOCAL_FILE="ticketing_system.py"

echo "🚀 Deploying $LOCAL_FILE to Raspberry Pi..."

# Function to run commands on remote Pi with password
run_remote_command() {
    local cmd="$1"
    expect -c "
        spawn ssh $PI_HOST $cmd
        expect \"password:\"
        send \"$PI_PASSWORD\r\"
        expect eof
    "
}

# Function to copy files to remote Pi with password
copy_to_remote() {
    local local_file="$1"
    local remote_path="$2"
    expect -c "
        spawn scp $local_file $PI_HOST:$remote_path
        expect \"password:\"
        send \"$PI_PASSWORD\r\"
        expect eof
    "
}

# Check if local file exists
if [ ! -f "$LOCAL_FILE" ]; then
    echo "❌ Error: $LOCAL_FILE not found in current directory"
    exit 1
fi

echo "📁 Checking remote directory structure..."
run_remote_command "ls -la $REMOTE_BASE_DIR/" 2>/dev/null || {
    echo "❌ Error: Remote directory $REMOTE_BASE_DIR not found"
    echo "Please ensure the Touch_e-Paper_Code directory exists on the Pi"
    exit 1
}

echo "📤 Copying $LOCAL_FILE to remote Pi..."
copy_to_remote "$LOCAL_FILE" "$REMOTE_EXAMPLES_DIR/"

echo "🔧 Setting executable permissions..."
run_remote_command "chmod +x $REMOTE_EXAMPLES_DIR/$LOCAL_FILE"

echo "🐍 Installing Python dependencies (if needed)..."
run_remote_command "pip3 install requests pillow --user" 2>/dev/null || echo "Dependencies might already be installed"

echo "🎯 Running the application on Pi..."
echo "=== OUTPUT FROM PI ==="

# Run the application and capture output
expect -c "
    spawn ssh $PI_HOST
    expect \"password:\"
    send \"$PI_PASSWORD\r\"
    expect \"$ \"
    send \"cd $REMOTE_EXAMPLES_DIR\r\"
    expect \"$ \"
    send \"python3 $LOCAL_FILE\r\"
    expect eof
" 2>/dev/null

echo "=== END OUTPUT ==="
echo "✅ Deployment completed!"
echo ""
echo "💡 To manually connect to the Pi and run the application:"
echo "   ssh $PI_HOST"
echo "   cd $REMOTE_EXAMPLES_DIR"
echo "   python3 $LOCAL_FILE"
echo ""
echo "🛑 To stop the application on Pi, press Ctrl+C in the SSH session"
