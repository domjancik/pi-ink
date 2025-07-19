#!/bin/bash

# Optimized E-ink Application Manager Script
# Manages e-ink touch screen applications with improved performance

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

# SSH options for better performance
SSH_OPTS="-o ConnectTimeout=5 -o BatchMode=no -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR"

# Available applications
APPS=(
    "ticketing_system.py"
    "eink_pomodoro.py"
    "eink_pomodoro_circular.py"
)

# Default app (can be overridden with --app parameter)
DEFAULT_APP="eink_pomodoro.py"
LOCAL_FILE="$DEFAULT_APP"

# E-ink app identification patterns (add more as needed)
EINK_APP_PATTERNS=(
    "ticketing_system.py"
    "eink_pomodoro.py"
    "eink_pomodoro_circular.py"
    "eink_"
    "epd2in13"
    "touch_"
    "display_"
)

# Function to check if SSH key authentication is available
check_ssh_key_auth() {
    if ssh $SSH_OPTS -o PasswordAuthentication=no "$PI_HOST" "exit" 2>/dev/null; then
        return 0
    else
        return 1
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
        " 2>/dev/null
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
        " 2>/dev/null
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
        " 2>/dev/null
    fi
}

# Function to show available apps
show_apps() {
    echo "📱 Available E-ink Applications:"
    for i in "${!APPS[@]}"; do
        app="${APPS[$i]}"
        if [ "$app" = "$LOCAL_FILE" ]; then
            echo "  $((i+1)). $app (current)"
        else
            echo "  $((i+1)). $app"
        fi
    done
    echo ""
}

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --app)
            if [ -n "$2" ]; then
                LOCAL_FILE="$2"
                shift 2
            else
                echo "❌ Error: --app requires an argument"
                exit 1
            fi
            ;;
        --list-apps)
            show_apps
            exit 0
            ;;
        *)
            COMMAND="$1"
            shift
            ;;
    esac
done

# Validate selected app
if [[ ! " ${APPS[@]} " =~ " ${LOCAL_FILE} " ]]; then
    echo "❌ Error: '$LOCAL_FILE' is not a valid app"
    show_apps
    exit 1
fi

echo "🔧 Managing E-ink Applications on Raspberry Pi (optimized)..."
echo "📱 Current app: $LOCAL_FILE"

# Check SSH authentication status
if check_ssh_key_auth; then
    echo "✅ Using SSH key authentication (fast)"
else
    echo "⚠️  Using password authentication (slower)"
fi

echo ""

# Function to stop running e-ink applications (optimized)
stop_eink_apps() {
    echo "🛑 Stopping any running e-ink applications..."
    
    # Build kill commands for batch execution
    local kill_commands=""
    for pattern in "${EINK_APP_PATTERNS[@]}"; do
        kill_commands+="pkill -f \"$pattern\" 2>/dev/null || true; "
    done
    
    # Add force kill commands
    kill_commands+="sleep 1; "
    for pattern in "${EINK_APP_PATTERNS[@]}"; do
        kill_commands+="pkill -9 -f \"$pattern\" 2>/dev/null || true; "
    done
    
    # Execute all kill commands in a single SSH session
    run_remote_batch "$kill_commands"
    
    echo "✅ E-ink applications stopped"
}

# Function to list running e-ink applications (optimized)
list_eink_apps() {
    echo "📋 Checking for running e-ink applications..."
    
    # Build grep pattern for all e-ink app patterns
    local pattern_string=""
    for pattern in "${EINK_APP_PATTERNS[@]}"; do
        if [ -z "$pattern_string" ]; then
            pattern_string="$pattern"
        else
            pattern_string="$pattern_string|$pattern"
        fi
    done
    
    # List processes in a single command
    local list_cmd="ps aux | grep -E '$pattern_string' | grep -v grep || echo 'No e-ink applications running'"
    run_remote_command "$list_cmd"
}

# Function to deploy and run application (optimized)
deploy_and_run() {
    echo "📤 Deploying $LOCAL_FILE to remote Pi..."
    
    # Check if local file exists
    if [ ! -f "$LOCAL_FILE" ]; then
        echo "❌ Error: $LOCAL_FILE not found in current directory"
        exit 1
    fi
    
    # Copy file to Pi
    copy_to_remote "$LOCAL_FILE" "$REMOTE_EXAMPLES_DIR/"
    
    # Set permissions, install dependencies, and run - all in one SSH session
    echo "🔧 Setting up and running application..."
    echo "=== OUTPUT FROM PI ==="
    
    # Create a compound command that runs everything in sequence without delays
    local setup_and_run_commands="chmod +x $REMOTE_EXAMPLES_DIR/$LOCAL_FILE && pip3 install requests pillow --user --quiet 2>/dev/null || echo 'Dependencies already installed'; cd $REMOTE_EXAMPLES_DIR && python3 $LOCAL_FILE"
    
    if check_ssh_key_auth; then
        ssh $SSH_OPTS "$PI_HOST" "$setup_and_run_commands"
    else
        expect -c "
            spawn ssh $SSH_OPTS $PI_HOST \"$setup_and_run_commands\"
            expect \"password:\"
            send \"$PI_PASSWORD\r\"
            expect eof
        "
    fi
    
    echo "=== END OUTPUT ==="
}

# Main script logic
case "${COMMAND:-run}" in
    "stop")
        stop_eink_apps
        ;;
    "list")
        list_eink_apps
        ;;
    "run")
        list_eink_apps
        stop_eink_apps
        deploy_and_run
        ;;
    "deploy")
        stop_eink_apps
        deploy_and_run
        ;;
    *)
        echo "Usage: $0 [OPTIONS] {run|stop|list|deploy}"
        echo ""
        echo "Commands:"
        echo "  run     - Stop existing apps, deploy, and run current app (default)"
        echo "  deploy  - Same as run"
        echo "  stop    - Stop all running e-ink applications"
        echo "  list    - List currently running e-ink applications"
        echo ""
        echo "Options:"
        echo "  --app <filename>  - Specify which app to deploy (default: $DEFAULT_APP)"
        echo "  --list-apps       - Show available applications"
        echo ""
        echo "Examples:"
        echo "  $0 run                                      # Run default app ($DEFAULT_APP)"
        echo "  $0 --app ticketing_system.py run           # Run ticketing system"
        echo "  $0 --app eink_pomodoro.py run              # Run pomodoro timer"
        echo "  $0 --app eink_pomodoro_circular.py run     # Run circular pomodoro timer"
        echo "  $0 --list-apps                             # Show available apps"
        echo ""
        echo "Current app to deploy: $LOCAL_FILE"
        echo ""
        echo "💡 Performance tip: Run './$(basename $0) --setup-ssh' to set up SSH key authentication for faster deployments"
        exit 1
        ;;
esac

echo "✅ Operation completed!"
