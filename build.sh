#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
echo "==> Backend deps"
pip install -r requirements.txt
echo "==> Frontend build"
cd frontend
npm install
npm run build
cd ..
echo "==> Copy SPA → ./static"
rm -rf static
mkdir -p static
cp -r frontend/dist/* static/
echo "==> Done. Start: uvicorn app.main:app --host 0.0.0.0 --port 8000"
