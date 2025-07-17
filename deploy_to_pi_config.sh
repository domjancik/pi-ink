#!/bin/bash

# Raspberry Pi E-ink Touch Screen Application Deployment Script (Configuration-based)
# This script deploys the current Python application to the Raspberry Pi using configuration file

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
REMOTE_BASE_DIR=$(jq -r '.pi_connection.base_dir' "$SCRIPT_DIR/$CONFIG_FILE")
REMOTE_EXAMPLES_DIR=$(jq -r '.pi_connection.examples_dir' "$SCRIPT_DIR/$CONFIG_FILE")
SSH_OPTS=$(jq -r '.pi_connection.ssh_options' "$SCRIPT_DIR/$CONFIG_FILE")
LOCAL_FILE=$(jq -r '.deployment.default_script' "$SCRIPT_DIR/$CONFIG_FILE")
PYTHON_DEPS=$(jq -r '.deployment.python_dependencies | join(" ")' "$SCRIPT_DIR/$CONFIG_FILE")

# Allow override of local file via command line argument
if [ -n "$1" ]; then
    LOCAL_FILE="$1"
fi

echo "🚀 Deploying $LOCAL_FILE to Raspberry Pi (config-based)..."
echo "🎯 Target: $PI_HOST"
echo "📁 Remote path: $REMOTE_EXAMPLES_DIR"
echo ""

# Function to check if SSH key authentication is available
check_ssh_key_auth() {
    if ssh $SSH_OPTS -o PasswordAuthentication=no "$PI_HOST" "exit" 2>/dev/null; then
        echo "✅ SSH key authentication available"
        return 0
    else
        echo "⚠️  SSH key authentication not available, using password authentication"
        return 1
    fi
}

# Function to set up SSH key authentication (one-time setup)
setup_ssh_key() {
    echo "🔑 Setting up SSH key authentication for better performance..."
    
    # Generate SSH key if it doesn't exist
    if [ ! -f ~/.ssh/id_rsa ]; then
        echo "📝 Generating SSH key..."
        ssh-keygen -t rsa -b 2048 -f ~/.ssh/id_rsa -N ""
    fi
    
    # Copy key to Pi
    echo "📤 Copying SSH key to Pi..."
    expect -c "
        spawn ssh-copy-id $SSH_OPTS $PI_HOST
        expect \"password:\"
        send \"$PI_PASSWORD\r\"
        expect eof
    "
    
    if check_ssh_key_auth; then
        echo "✅ SSH key authentication set up successfully!"
        echo "💡 Future deployments will be much faster!"
    else
        echo "❌ SSH key setup failed, falling back to password authentication"
    fi
}

# Function to run commands on remote Pi (optimized)
run_remote_command() {
    local cmd="$1"
    if check_ssh_key_auth; then
        ssh $SSH_OPTS "$PI_HOST" "$cmd"
    else
        expect -c "
            spawn ssh $SSH_OPTS $PI_HOST $cmd
            expect \"password:\"
            send \"$PI_PASSWORD\r\"
            expect eof
        "
    fi
}

# Function to copy files to remote Pi (optimized)
copy_to_remote() {
    local local_file="$1"
    local remote_path="$2"
    if check_ssh_key_auth; then
        scp $SSH_OPTS "$local_file" "$PI_HOST:$remote_path"
    else
        expect -c "
            spawn scp $SSH_OPTS $local_file $PI_HOST:$remote_path
            expect \"password:\"
            send \"$PI_PASSWORD\r\"
            expect eof
        "
    fi
}

# Function to run multiple commands in a single SSH session (most efficient)
run_remote_batch() {
    local commands="$1"
    if check_ssh_key_auth; then
        ssh $SSH_OPTS "$PI_HOST" "$commands"
    else
        expect -c "
            spawn ssh $SSH_OPTS $PI_HOST
            expect \"password:\"
            send \"$PI_PASSWORD\r\"
            expect \"$ \"
            send \"$commands\r\"
            expect \"$ \"
            send \"exit\r\"
            expect eof
        "
    fi
}

# Check if local file exists
if [ ! -f "$LOCAL_FILE" ]; then
    echo "❌ Error: $LOCAL_FILE not found in current directory"
    echo "Available Python files:"
    ls -la *.py 2>/dev/null || echo "No Python files found"
    exit 1
fi

# Offer to set up SSH key authentication if not available
if ! check_ssh_key_auth; then
    echo ""
    echo "🔧 To significantly improve deployment speed, we can set up SSH key authentication."
    read -p "Would you like to set up SSH key authentication now? (y/N): " setup_key
    if [[ $setup_key =~ ^[Yy]$ ]]; then
        setup_ssh_key
    fi
fi

echo "📁 Checking remote directory and copying file..."

# Run multiple operations in a single SSH session for better performance
batch_commands="
ls -la $REMOTE_BASE_DIR/ > /dev/null 2>&1 || { echo 'Error: Remote directory not found'; exit 1; }
echo 'Directory check passed'
"

if ! run_remote_batch "$batch_commands"; then
    echo "❌ Error: Remote directory $REMOTE_BASE_DIR not found"
    echo "Please ensure the Touch_e-Paper_Code directory exists on the Pi"
    exit 1
fi

echo "📤 Copying $LOCAL_FILE to remote Pi..."
copy_to_remote "$LOCAL_FILE" "$REMOTE_EXAMPLES_DIR/"

echo "🔧 Setting permissions and installing dependencies..."
# Batch multiple operations together
setup_commands="
chmod +x $REMOTE_EXAMPLES_DIR/$LOCAL_FILE
pip3 install $PYTHON_DEPS --user --quiet 2>/dev/null || echo 'Dependencies already installed'
echo 'Setup completed'
"

run_remote_batch "$setup_commands"

echo "🎯 Running the application on Pi..."
echo "=== OUTPUT FROM PI ==="

# Run the application with a single command
if check_ssh_key_auth; then
    ssh $SSH_OPTS "$PI_HOST" "cd $REMOTE_EXAMPLES_DIR && python3 $LOCAL_FILE"
else
    expect -c "
        spawn ssh $SSH_OPTS $PI_HOST \"cd $REMOTE_EXAMPLES_DIR && python3 $LOCAL_FILE\"
        expect \"password:\"
        send \"$PI_PASSWORD\r\"
        expect eof
    "
fi

echo "=== END OUTPUT ==="
echo "✅ Deployment completed!"
echo ""
echo "📋 Configuration used:"
echo "  • Pi Host: $PI_HOST"
echo "  • Remote Directory: $REMOTE_EXAMPLES_DIR"
echo "  • Python Dependencies: $PYTHON_DEPS"
echo ""
echo "💡 To manually connect to the Pi and run the application:"
echo "   ssh $PI_HOST"
echo "   cd $REMOTE_EXAMPLES_DIR"
echo "   python3 $LOCAL_FILE"
echo ""
echo "🔧 To modify configuration, edit $CONFIG_FILE"
echo "🛑 To stop the application on Pi, press Ctrl+C in the SSH session"
