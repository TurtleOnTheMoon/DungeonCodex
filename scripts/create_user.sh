#!/usr/bin/env bash
# Convenience wrapper for admin user creation.
# Usage: bash scripts/create_user.sh <user_id> "<display_name>"
set -euo pipefail

SERVER_URL="${SERVER_URL:-http://localhost:8000}"
ADMIN_KEY="${ADMIN_KEY:-}"

if [[ -z "$ADMIN_KEY" ]]; then
    echo "ERROR: ADMIN_KEY environment variable is not set."
    echo "Usage: ADMIN_KEY=yourkey bash scripts/create_user.sh <user_id> \"<display_name>\""
    exit 1
fi

if [[ $# -lt 2 ]]; then
    echo "Usage: bash scripts/create_user.sh <user_id> \"<display_name>\""
    exit 1
fi

USER_ID="$1"
DISPLAY_NAME="$2"

echo "[create_user] Creating user: $USER_ID ($DISPLAY_NAME)"

RESPONSE=$(curl -sf -X POST "$SERVER_URL/admin/users/create" \
    -H "Content-Type: application/json" \
    -H "X-Admin-Key: $ADMIN_KEY" \
    -d "{\"user_id\": \"$USER_ID\", \"display_name\": \"$DISPLAY_NAME\"}")

echo ""
echo "=== USER CREATED ==="
echo "$RESPONSE" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(f'User ID     : {data[\"user_id\"]}')
print(f'Access Code : {data[\"access_code\"]}')
print(f'Note        : {data[\"message\"]}')
"
echo "===================="
