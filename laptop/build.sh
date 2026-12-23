#!/usr/bin/env bash
# Builds the laptop (web) version of the TEST app into laptop/dist.
# Run from anywhere: bash laptop/build.sh
#
# Nothing here changes the phone app: the web-only packages are installed
# without touching package.json (adding them there changes the phone build's
# fingerprint and would force a new APK), and metro.config.js / public/ are
# put at the repo root only for the length of this build.
set -euo pipefail
cd "$(dirname "$0")/.."

WEB_PKGS="react-dom@19.3.0 react-native-web@~0.21.4 @expo/metro-runtime@~58.0.14 maplibre-gl@5.24.2"

[ -d node_modules/expo ] || npm ci --no-audit --no-fund
[ -d node_modules/react-native-web ] && [ -d node_modules/maplibre-gl ] || npm install --no-save --no-audit --no-fund $WEB_PKGS

cleanup() { rm -f metro.config.js; rm -rf public; }
trap cleanup EXIT
cp laptop/metro.config.js metro.config.js
rm -rf public && mkdir -p public/vendor
cp -r laptop/public/. public/
cp node_modules/maplibre-gl/dist/maplibre-gl.js node_modules/maplibre-gl/dist/maplibre-gl.css public/vendor/

rm -rf laptop/dist
APP_VARIANT=test EXPO_NO_TELEMETRY=1 npx expo export -p web --output-dir laptop/dist "$@"
# one page app: every address opens the app
printf '/*  /index.html  200\n' > laptop/dist/_redirects
# keep it out of search engines, and always fetch the newest app code
printf '/*\n  X-Robots-Tag: noindex, nofollow\n/index.html\n  Cache-Control: no-cache\n/pf-sw.js\n  Cache-Control: no-cache\n' > laptop/dist/_headers
printf 'User-agent: *\nDisallow: /\n' > laptop/dist/robots.txt
# which code this is: the commit it was built from and when (open /version.txt on the site)
printf '%s\n%s\n' "$(git rev-parse --short HEAD 2>/dev/null || echo "${COMMIT_REF:-unknown}")" "$(date -u +%Y-%m-%dT%H:%MZ)" > laptop/dist/version.txt
echo "Built laptop/dist"
