#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/frontend"
if [ ! -d "node_modules" ]; then
  echo "Installing npm packages..."
  npm install
fi
echo ""
echo "Frontend starting at http://127.0.0.1:5173"
echo ""
npm run dev
