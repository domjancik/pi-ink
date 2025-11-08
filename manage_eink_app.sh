#!/bin/bash

# E-ink Application Manager Script
# Manages e-ink touch screen applications by ensuring only one runs at a time

# Load configuration from pi_config.json
CONFIG_FILE="pi_config.json"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Check if config file exists
if [ ! -f "$SCRIPT_DIR/$CONFIG_FILE" ]; then
    echo "❌ Error: Configuration file $CONFIG_FILE not found"
    echo "Please ensure pi_config.json exists or use deploy_to_pi_config.sh instead"
    exit 1
fi

# Check if jq is available
if ! command -v jq &> /dev/null; then
    echo "❌ Error: jq is required but not installed"
    echo "Please install jq with: brew install jq"
    echo "Or use deploy_to_pi_config.sh instead"
    exit 1
fi

# Load configuration
PI_HOST=$(jq -r '.pi_connection.host' "$SCRIPT_DIR/$CONFIG_FILE")
PI_PASSWORD=$(jq -r '.pi_connection.password' "$SCRIPT_DIR/$CONFIG_FILE")
REMOTE_EXAMPLES_DIR=$(jq -r '.pi_connection.examples_dir' "$SCRIPT_DIR/$CONFIG_FILE")
SSH_OPTS=$(jq -r '.pi_connection.ssh_options' "$SCRIPT_DIR/$CONFIG_FILE")

# Available applications (discovered dynamically)
APPS=()

# Default app (can be overridden with --app parameter)
DEFAULT_APP="eink_pomodoro.py"
LOCAL_FILE="$DEFAULT_APP"

# Scene manager support
SCENE_MANAGER_FILE="eink_scene_manager.py"

# Function to discover Python applications in current directory
discover_apps() {
    APPS=()
    for file in *.py; do
        if [ -f "$file" ]; then
            APPS+=("$file")
        fi
    done
}

# Function to extract app metadata from Python file
get_app_metadata() {
    local app_file="$1"
    local metadata=""
    
    if [ -f "$app_file" ]; then
        # Look for app metadata in comments (format: # APP_META: description)
        metadata=$(grep -m 1 "^# APP_META:" "$app_file" 2>/dev/null | sed 's/^# APP_META: *//' | head -1)
        
        # If no APP_META found, try to extract from docstring
        if [ -z "$metadata" ]; then
            metadata=$(python3 -c "
try:
    import ast
    with open('$app_file', 'r') as f:
        tree = ast.parse(f.read())
    docstring = ast.get_docstring(tree)
    if docstring:
        # Get first line of docstring
        print(docstring.split('\n')[0])
except:
    pass
" 2>/dev/null)
        fi
        
        # If still no metadata, check for class/function names that suggest e-ink app
        if [ -z "$metadata" ]; then
            if grep -q "EInkApp\|EPD\|eink\|pomodoro\|display" "$app_file" 2>/dev/null; then
                metadata="E-Ink Application"
            else
                metadata="Python Application"
            fi
        fi
    fi
    
    echo "$metadata"
}

# E-ink app identification patterns (add more as needed)
EINK_APP_PATTERNS=(
    "ticketing_system.py"
    "eink_pomodoro.py"
    "eink_pomodoro_circular.py"
    "eink_simon_says.py"
    "eink_scene_manager.py"
    "eink_"
    "epd2in13"
    "touch_"
    "display_"
)

# Function to discover library-based apps specifically
discover_library_apps() {
    echo "📚 Library-based E-Ink Applications (compatible with Scene Manager):"
    local count=0
    for file in *.py; do
        if [ -f "$file" ] && [ "$file" != "eink_ui_lib.py" ] && [ "$file" != "eink_scene_manager.py" ]; then
            # Check if file uses the UI library
            if grep -q "from eink_ui_lib import" "$file" 2>/dev/null; then
                ((count++))
                metadata=$(get_app_metadata "$file")
                echo "  $count. $file - $metadata"
            fi
        fi
    done
    
    if [ $count -eq 0 ]; then
        echo "  No library-based apps found."
        echo "  Apps must import from 'eink_ui_lib' and have '# APP_META:' comment."
    else
        echo ""
        echo "💡 Tip: Use --scene-manager to run all library apps together!"
    fi
    echo ""
}

# Function to show available apps with metadata
show_apps() {
    discover_apps
    echo "📱 Available Python Applications:"
    for i in "${!APPS[@]}"; do
        app="${APPS[$i]}"
        metadata=$(get_app_metadata "$app")
        if [ "$app" = "$LOCAL_FILE" ]; then
            echo "  $((i+1)). $app (current) - $metadata"
        else
            echo "  $((i+1)). $app - $metadata"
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
        --scene-manager)
            LOCAL_FILE="$SCENE_MANAGER_FILE"
            echo "🎭 Switching to Scene Manager mode"
            shift
            ;;
        --library-apps)
            echo "📚 Discovering library-based apps for scene manager..."
            discover_library_apps
            exit 0
            ;;
        *)
            COMMAND="$1"
            shift
            ;;
    esac
done

# Discover and validate selected app
discover_apps

# Check if file exists (more important than being in known list)
if [ ! -f "$LOCAL_FILE" ]; then
    echo "❌ Error: '$LOCAL_FILE' not found in current directory"
    show_apps
    exit 1
fi

# Check if it's a Python file
if [[ ! "$LOCAL_FILE" =~ \.py$ ]]; then
    echo "⚠️  Warning: '$LOCAL_FILE' is not a Python file (.py)"
    echo "   Attempting to run anyway..."
fi

# Show warning if not in discovered apps (shouldn't happen now, but safety check)
if [[ ! " ${APPS[@]} " =~ " ${LOCAL_FILE} " ]]; then
    echo "⚠️  Warning: '$LOCAL_FILE' was not auto-discovered as a Python app"
    echo "   This might indicate the file has issues, but attempting to run anyway..."
fi

echo "🔧 Managing E-ink Applications on Raspberry Pi..."
echo "📱 Current app: $LOCAL_FILE"
echo ""

# Function to run commands on remote Pi with password
run_remote_command() {
    local cmd="$1"
    expect -c "
        spawn ssh $PI_HOST $cmd
        expect \"password:\"
        send \"$PI_PASSWORD\r\"
        expect eof
    " 2>/dev/null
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
    " 2>/dev/null
}

# Function to stop running e-ink applications
stop_eink_apps() {
    echo "🛑 Stopping any running e-ink applications..."
    
    # Kill processes one by one to avoid command issues
    for pattern in "${EINK_APP_PATTERNS[@]}"; do
        local kill_cmd="pkill -f \"$pattern\" 2>/dev/null || true"
        run_remote_command "$kill_cmd"
    done
    
    # Give processes time to terminate gracefully
    sleep 2
    
    # Force kill any remaining processes
    for pattern in "${EINK_APP_PATTERNS[@]}"; do
        local force_kill_cmd="pkill -9 -f \"$pattern\" 2>/dev/null || true"
        run_remote_command "$force_kill_cmd"
    done
    
    echo "✅ E-ink applications stopped"
}

# Function to list running e-ink applications
list_eink_apps() {
    echo "📋 Checking for running e-ink applications..."
    
    # Build grep pattern for all e-ink app patterns
    local pattern_string=""
    for pattern in "${EINK_APP_PATTERNS[@]}"; do
        if [ -z "$pattern_string" ]; then
            pattern_string="$pattern"
        else
            pattern_string="$pattern_string\\|$pattern"
        fi
    done
    
    # List processes matching e-ink patterns
    local list_cmd="ps aux | grep -E \"$pattern_string\" | grep -v grep || echo 'No e-ink applications running'"
    run_remote_command "$list_cmd"
}

# Function to deploy and run application
deploy_and_run() {
    echo "📤 Deploying $LOCAL_FILE to remote Pi..."
    
    # Check if local file exists
    if [ ! -f "$LOCAL_FILE" ]; then
        echo "❌ Error: $LOCAL_FILE not found in current directory"
        exit 1
    fi
    
    # Copy file to Pi
    copy_to_remote "$LOCAL_FILE" "$REMOTE_EXAMPLES_DIR/"
    
    # Set executable permissions
    run_remote_command "chmod +x $REMOTE_EXAMPLES_DIR/$LOCAL_FILE"
    
    # Install dependencies if needed
    echo "🐍 Ensuring Python dependencies are installed..."
    run_remote_command "pip3 install requests pillow --user" 2>/dev/null || echo "Dependencies check completed"
    
    echo "🎯 Running $LOCAL_FILE on Pi..."
    echo "=== OUTPUT FROM PI ==="
    
    # Run the application interactively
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
        echo "  --scene-manager   - Run the scene manager (switch between multiple apps)"
        echo "  --list-apps       - Show available applications"
        echo "  --library-apps    - Show library-based apps (compatible with scene manager)"
        echo ""
        echo "Examples:"
        echo "  $0 run                                      # Run default app ($DEFAULT_APP)"
        echo "  $0 --scene-manager run                      # Run scene manager (multi-app mode)"
        echo "  $0 --app eink_pomodoro_lib.py run          # Run library-based pomodoro"
        echo "  $0 --app eink_simon_says.py run            # Run Simon Says game"
        echo "  $0 --list-apps                             # Show all available apps"
        echo "  $0 --library-apps                          # Show library-compatible apps"
        echo ""
        echo "Current app to deploy: $LOCAL_FILE"
        exit 1
        ;;
esac

echo "✅ Operation completed!"
