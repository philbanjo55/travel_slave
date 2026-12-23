// Laptop (web) build only. laptop/build.sh copies this file to the repo root
// just before `expo export -p web`; the phone builds never see it.
// On the web, the phone-only parts are swapped for the stand-ins in laptop/shims.
const path = require('path');
const { getDefaultConfig } = require('expo/metro-config');

const root = __dirname.endsWith('laptop') ? path.dirname(__dirname) : __dirname;
const shim = name => path.join(root, 'laptop', 'shims', name);
const SWAPS = {
  'react-native-maps': shim('maps.tsx'),
  'react-native-webview': shim('webview.tsx'),
  'expo-file-system/legacy': shim('fileSystem.ts'),
  'expo-notifications': shim('notifications.ts'),
};

const config = getDefaultConfig(root);
const next = config.resolver.resolveRequest;
config.resolver.resolveRequest = (context, moduleName, platform) => {
  if (platform === 'web' && SWAPS[moduleName]) return { type: 'sourceFile', filePath: SWAPS[moduleName] };
  // react-native-web's Alert does nothing: see laptop/shims/alert.ts
  if (platform === 'web' && (moduleName === 'react-native-web/dist/exports/Alert' || (/(^|\/)exports\/Alert(\/index(\.js)?)?$/.test(moduleName) && /react-native-web[\\/]/.test(context.originModulePath)))) {
    return { type: 'sourceFile', filePath: shim('alert.ts') };
  }
  // the stack navigator's screen holder: see laptop/shims/stackCardContent.tsx (nothing scrolled without it)
  if (platform === 'web' && /(^|\/)CardContent(\.js)?$/.test(moduleName) && /@react-navigation[\\/]stack[\\/]/.test(context.originModulePath)) {
    return { type: 'sourceFile', filePath: shim('stackCardContent.tsx') };
  }
  return (next ?? context.resolveRequest)(context, moduleName, platform);
};
module.exports = config;
