// Stand-alone check page for the laptop stand-ins (maps, web view, saved files).
// Made-up coordinates only: it never talks to the database. Built by laptop/check/build.js.
import React, { useEffect, useRef, useState } from 'react';
import { AppRegistry, Text, View } from 'react-native';
import MapView, { Circle, Marker, Polygon, Polyline } from 'react-native-maps';
import { WebView } from 'react-native-webview';
import * as FileSystem from 'expo-file-system/legacy';

const A = { latitude: 43.7904, longitude: -110.6818 };   // a made-up stand spot
const B = { latitude: 43.7412, longitude: -110.8024 };   // a made-up subject
const HTML = '<!doctype html><html><head><title>t</title></head><body style="margin:0;background:#123;color:#fff">inner<script>window.ReactNativeWebView.postMessage(JSON.stringify({hello:1}));window.say=function(x){window.ReactNativeWebView.postMessage(JSON.stringify({said:x}))}</script></body></html>';

function Page() {
  const map = useRef<any>(null);
  const web = useRef<any>(null);
  const [out, setOut] = useState<Record<string, any>>({});
  const put = (k: string, v: any) => setOut(o => ({ ...o, [k]: v }));
  const [pin, setPin] = useState(A);

  useEffect(() => {
    (window as any).pfCheck = { map, web, put };
    (async () => {
      try {
        const dir = `${FileSystem.documentDirectory}pf_check/`;
        await FileSystem.makeDirectoryAsync(dir, { intermediates: true });
        await FileSystem.writeAsStringAsync(`${dir}a.tmp`, JSON.stringify({ n: 7 }));
        await FileSystem.moveAsync({ from: `${dir}a.tmp`, to: `${dir}a.json` });
        const info = await FileSystem.getInfoAsync(`${dir}a.json`);
        const gone = await FileSystem.getInfoAsync(`${dir}a.tmp`);
        const text = await FileSystem.readAsStringAsync(`${dir}a.json`);
        await FileSystem.writeAsStringAsync(`${dir}b.bin`, 'aGVsbG8=', { encoding: 'base64' as any });
        const b64 = await FileSystem.readAsStringAsync(`${dir}b.bin`, { encoding: 'base64' as any });
        const names = (await FileSystem.readDirectoryAsync(dir)).sort();
        const served = await fetch(`${dir}a.json`).then(r => r.status).catch(e => String(e));
        await FileSystem.deleteAsync(`${dir}b.bin`, { idempotent: true });
        const after = (await FileSystem.readDirectoryAsync(dir)).sort();
        put('fs', { exists: info.exists, size: info.size, tmpGone: !gone.exists, text, b64, names, served, after });
      } catch (e) { put('fs', { error: String(e) }); }
    })();
  }, []);

  return (
    <View style={{ flex: 1, flexDirection: 'row', backgroundColor: '#0a0a0a' }}>
      <View style={{ flex: 2 }}>
        <MapView
          ref={map}
          style={{ position: 'absolute', left: 0, top: 0, right: 0, bottom: 0 }}
          mapType="satellite"
          initialCamera={{ center: A, heading: 30, pitch: 0, zoom: 12, altitude: 0 }}
          onPress={e => put('press', e.nativeEvent.coordinate)}
          onLongPress={e => put('longPress', e.nativeEvent.coordinate)}
          onRegionChangeComplete={r => put('region', r)}
          onMapReady={() => put('ready', true)}
          rotateEnabled={false}
        >
          <Polyline coordinates={[A, B]} strokeColor="#ffffff" strokeWidth={3} lineDashPattern={[8, 5]} />
          <Polygon coordinates={[A, { latitude: 43.80, longitude: -110.74 }, { latitude: 43.76, longitude: -110.72 }]} fillColor="rgba(240,176,74,0.35)" strokeColor="#F0B04A" strokeWidth={2} />
          <Circle center={B} radius={900} fillColor="#000000" strokeColor="#ffffff" strokeWidth={2} />
          <Marker coordinate={B} anchor={{ x: 0.5, y: 0.5 }} onPress={() => put('markerPress', 'S1')} accessibilityLabel="Shot S1">
            <View style={{ alignItems: 'center' }}>
              <View style={{ width: 16, height: 16, borderRadius: 8, backgroundColor: '#F0B04A', borderWidth: 2, borderColor: '#fff' }} />
              <Text style={{ color: '#fff', fontSize: 12, fontWeight: '700' }}>S1 ★</Text>
            </View>
          </Marker>
          <Marker coordinate={pin} draggable pinColor="#E5484D" title="Made-up pin" onDragEnd={e => { setPin(e.nativeEvent.coordinate); put('dragEnd', e.nativeEvent.coordinate); }} />
        </MapView>
      </View>
      <View style={{ flex: 1, padding: 12 }}>
        <View style={{ height: 120 }}>
          <WebView ref={web} source={{ html: HTML }} originWhitelist={['*']} onMessage={(e: any) => put('web', [...(out.web ?? []), e.nativeEvent.data])} style={{ flex: 1 }} />
        </View>
        <Text accessibilityLabel="out" style={{ color: '#fff', fontSize: 11, fontFamily: 'monospace', marginTop: 8 }}>{JSON.stringify(out, null, 1)}</Text>
      </View>
    </View>
  );
}

AppRegistry.registerComponent('check', () => Page);
AppRegistry.runApplication('check', { rootTag: document.getElementById('root') });
