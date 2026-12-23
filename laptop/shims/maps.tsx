// Web stand-in for react-native-maps (laptop version), drawn with MapLibre GL.
// Same parts the app uses on the phone: MapView (camera with heading, region,
// presses, ref calls), Marker (own views or a pin, draggable), Polyline,
// Polygon and Circle. Zoom numbers are Google's (256 px tiles), so the app's
// own metres-per-pixel sums hold: MapLibre's zoom is Google's minus one.
//
// Pictures: Esri World Imagery (satellite), Esri World Topo (terrain),
// CARTO dark (the app's dark map) and OpenStreetMap (standard).
import React, { createContext, forwardRef, useContext, useEffect, useImperativeHandle, useMemo, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { View } from 'react-native';

export const PROVIDER_GOOGLE = 'google';
export const PROVIDER_DEFAULT = undefined;

type LL = { latitude: number; longitude: number };
type Camera = { center?: LL; heading?: number; pitch?: number; zoom?: number; altitude?: number };
type Region = LL & { latitudeDelta: number; longitudeDelta: number };

// ── the map library, loaded once from this site (laptop/build.sh puts it in /vendor) ──
let lib: Promise<any> | null = null;
function loadLib(): Promise<any> {
  if (!lib) {
    lib = new Promise((resolve, reject) => {
      const w = window as any;
      if (w.maplibregl) return resolve(w.maplibregl);
      const css = document.createElement('link');
      css.rel = 'stylesheet'; css.href = '/vendor/maplibre-gl.css';
      document.head.appendChild(css);
      const extra = document.createElement('style');
      extra.textContent = '.pf-marker{cursor:pointer}.pf-marker>div{display:flex;flex-direction:column}.maplibregl-ctrl-attrib{font-size:9px;opacity:.7}.pf-pop .maplibregl-popup-content{background:#1b1b1b;color:#fff;padding:6px 10px;font:13px system-ui,sans-serif;border-radius:6px}.pf-pop .maplibregl-popup-tip{border-top-color:#1b1b1b;border-bottom-color:#1b1b1b}';
      document.head.appendChild(extra);
      const s = document.createElement('script');
      s.src = '/vendor/maplibre-gl.js';
      s.onload = () => (w.maplibregl ? resolve(w.maplibregl) : reject(new Error('map library did not load')));
      s.onerror = () => reject(new Error('map library did not load'));
      document.head.appendChild(s);
    });
  }
  return lib;
}

const ESRI = 'https://server.arcgisonline.com/ArcGIS/rest/services';
function styleFor(mapType: string | undefined, dark: boolean): any {
  const raster = (tiles: string[], attribution: string, maxzoom: number) => ({ type: 'raster', tiles, tileSize: 256, attribution, maxzoom });
  const sources: any = {}; const layers: any[] = [{ id: 'bg', type: 'background', paint: { 'background-color': dark || mapType === 'satellite' || mapType === 'hybrid' ? '#0a0a0a' : '#e8e6e1' } }];
  if (mapType === 'satellite' || mapType === 'hybrid') {
    sources.base = raster([`${ESRI}/World_Imagery/MapServer/tile/{z}/{y}/{x}`], 'Imagery © Esri, Maxar, Earthstar Geographics', 18);
    layers.push({ id: 'base', type: 'raster', source: 'base' });
    if (mapType === 'hybrid') {
      sources.labels = raster([`${ESRI}/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}`], '', 18);
      layers.push({ id: 'labels', type: 'raster', source: 'labels' });
    }
  } else if (mapType === 'terrain') {
    sources.base = raster([`${ESRI}/World_Topo_Map/MapServer/tile/{z}/{y}/{x}`], '© Esri and contributors', 18);
    layers.push({ id: 'base', type: 'raster', source: 'base' });
  } else if (dark) {
    sources.base = raster(['https://basemaps.cartocdn.com/dark_all/{z}/{x}/{y}@2x.png'], '© OpenStreetMap contributors © CARTO', 19);
    layers.push({ id: 'base', type: 'raster', source: 'base' });
  } else {
    sources.base = raster(['https://tile.openstreetmap.org/{z}/{x}/{y}.png'], '© OpenStreetMap contributors', 19);
    layers.push({ id: 'base', type: 'raster', source: 'base' });
  }
  return { version: 8, sources, layers };
}

const toLL = (c: { lat: number; lng: number }): LL => ({ latitude: c.lat, longitude: c.lng });
const lngLat = (c: LL): [number, number] => [c.longitude, c.latitude];

function camOptions(c: Camera): any {
  const o: any = {};
  if (c.center) o.center = lngLat(c.center);
  if (c.zoom != null) o.zoom = c.zoom - 1;
  if (c.heading != null) o.bearing = c.heading;
  if (c.pitch != null) o.pitch = c.pitch;
  return o;
}
function regionBounds(r: Region): [[number, number], [number, number]] {
  return [[r.longitude - r.longitudeDelta / 2, r.latitude - r.latitudeDelta / 2], [r.longitude + r.longitudeDelta / 2, r.latitude + r.latitudeDelta / 2]];
}
function regionOf(map: any): Region {
  const b = map.getBounds(), c = map.getCenter();
  return { latitude: c.lat, longitude: c.lng, latitudeDelta: Math.abs(b.getNorth() - b.getSouth()), longitudeDelta: Math.abs(b.getEast() - b.getWest()) };
}

type Ctx = { map: any; gl: any; nextId: () => string };
const MapCtx = createContext<Ctx | null>(null);
let ids = 0;

const MapView = forwardRef<any, any>(function MapView(props, ref) {
  const {
    style, children, mapType, customMapStyle, initialRegion, initialCamera, region, camera,
    onPress, onLongPress, onRegionChange, onRegionChangeComplete, onMapReady, onLayout,
    scrollEnabled = true, zoomEnabled = true, rotateEnabled = true, pitchEnabled = true, showsUserLocation,
    accessibilityLabel,
  } = props;
  const box = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<any>(null);
  const [ctx, setCtx] = useState<Ctx | null>(null);
  const queue = useRef<((m: any) => void)[]>([]);
  const cb = useRef<any>({}); cb.current = { onPress, onLongPress, onRegionChange, onRegionChangeComplete, onMapReady };
  const dark = !!customMapStyle;
  const styleKey = `${mapType ?? 'standard'}|${dark ? 1 : 0}`;
  const firstStyle = useRef(styleKey);

  useEffect(() => {
    let gone = false; let map: any = null;
    loadLib().then(gl => {
      if (gone || !box.current) return;
      const start: any = initialCamera ? camOptions(initialCamera) : camera ? camOptions(camera) : {};
      const startRegion: Region | undefined = region ?? initialRegion;
      map = new gl.Map({
        container: box.current,
        style: styleFor(mapType, dark),
        center: start.center ?? (startRegion ? [startRegion.longitude, startRegion.latitude] : [0, 20]),
        zoom: start.zoom ?? 1,
        bearing: start.bearing ?? 0,
        pitch: 0,
        maxPitch: 0,
        attributionControl: { compact: true },
        dragRotate: false,
        pitchWithRotate: false,
        renderWorldCopies: true,
        fadeDuration: 0,
      });
      mapRef.current = map;
      for (const f of queue.current.splice(0)) f(map);
      if (!initialCamera && !camera && startRegion) map.fitBounds(regionBounds(startRegion), { animate: false, padding: 0 });
      let byUser = false;
      map.on('movestart', (e: any) => { byUser = !!e.originalEvent; });
      map.on('move', () => cb.current.onRegionChange?.(regionOf(map), { isGesture: byUser }));
      map.on('moveend', () => cb.current.onRegionChangeComplete?.(regionOf(map), { isGesture: byUser }));
      const press = (e: any) => ({ nativeEvent: { coordinate: toLL(e.lngLat), position: { x: e.point.x, y: e.point.y } } });
      const onMarker = (e: any) => !!(e.originalEvent?.target as any)?.closest?.('.pf-marker');
      map.on('click', (e: any) => { if (!onMarker(e)) cb.current.onPress?.(press(e)); });
      // a long press on the phone = a right click (or a held click) on the laptop
      map.on('contextmenu', (e: any) => { e.preventDefault?.(); if (!onMarker(e)) cb.current.onLongPress?.(press(e)); });
      let hold: any = null;
      map.on('mousedown', (e: any) => { if (e.originalEvent?.button !== 0 || onMarker(e)) return; clearTimeout(hold); hold = setTimeout(() => cb.current.onLongPress?.(press(e)), 650); });
      for (const ev of ['mouseup', 'mousemove', 'dragstart', 'zoomstart']) map.on(ev, () => clearTimeout(hold));
      map.once('load', () => {
        if (gone) return;
        setCtx({ map, gl, nextId: () => `pf${++ids}` });
        cb.current.onMapReady?.();
        cb.current.onRegionChangeComplete?.(regionOf(map), { isGesture: false });
      });
    }).catch(e => console.warn('[map]', e));
    return () => { gone = true; try { map?.remove(); } catch { /* already gone */ } mapRef.current = null; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // which gestures are on
  useEffect(() => {
    const m = ctx?.map; if (!m) return;
    const set = (h: any, on: boolean) => { if (h) (on ? h.enable() : h.disable()); };
    set(m.dragPan, !!scrollEnabled);
    set(m.scrollZoom, !!zoomEnabled); set(m.doubleClickZoom, !!zoomEnabled); set(m.boxZoom, false);
    set(m.touchZoomRotate, !!zoomEnabled || !!rotateEnabled);
    if (m.touchZoomRotate) (rotateEnabled ? m.touchZoomRotate.enableRotation() : m.touchZoomRotate.disableRotation());
    set(m.keyboard, !!scrollEnabled);
    set(m.touchPitch, false);
  }, [ctx, scrollEnabled, zoomEnabled, rotateEnabled, pitchEnabled]);

  // satellite / map switch after the map is up: swap the picture under the shapes
  useEffect(() => {
    const m = ctx?.map; if (!m || firstStyle.current === styleKey) return;
    firstStyle.current = styleKey;
    const next = styleFor(mapType, dark);
    const first = m.getStyle().layers.find((l: any) => String(l.id).startsWith('pf'))?.id;
    for (const id of ['labels', 'base']) { if (m.getLayer(id)) m.removeLayer(id); if (m.getSource(id)) m.removeSource(id); }
    for (const [id, src] of Object.entries(next.sources)) m.addSource(id, src as any);
    for (const l of next.layers) { if (l.id === 'bg') m.setPaintProperty('bg', 'background-color', l.paint['background-color']); else m.addLayer(l, first); }
  }, [ctx, styleKey, mapType, dark]);

  // controlled camera / region, when a screen passes one
  const regionKey = region ? `${region.latitude},${region.longitude},${region.latitudeDelta},${region.longitudeDelta}` : '';
  useEffect(() => { if (ctx?.map && region) ctx.map.fitBounds(regionBounds(region), { animate: false, padding: 0 }); /* eslint-disable-next-line */ }, [ctx, regionKey]);
  const cameraKey = camera ? JSON.stringify(camera) : '';
  useEffect(() => { if (ctx?.map && camera) ctx.map.jumpTo(camOptions(camera)); /* eslint-disable-next-line */ }, [ctx, cameraKey]);

  // the blue "you are here" dot, only when the browser has already been allowed to know where it is
  useEffect(() => {
    const m = ctx?.map; if (!m || !showsUserLocation || !navigator.geolocation) return;
    let watch: number | null = null; let dot: any = null; let off = false;
    const go = () => {
      watch = navigator.geolocation.watchPosition(p => {
        if (off) return;
        if (!dot) {
          const el = document.createElement('div');
          el.style.cssText = 'width:14px;height:14px;border-radius:7px;background:#4285F4;border:2px solid #fff;box-shadow:0 0 0 1px rgba(0,0,0,.3)';
          dot = new ctx!.gl.Marker({ element: el }).setLngLat([p.coords.longitude, p.coords.latitude]).addTo(m);
        } else dot.setLngLat([p.coords.longitude, p.coords.latitude]);
      }, () => {}, { enableHighAccuracy: true });
    };
    const perms: any = (navigator as any).permissions;
    if (perms?.query) perms.query({ name: 'geolocation' }).then((r: any) => { if (!off && r.state === 'granted') go(); }).catch(() => {});
    return () => { off = true; if (watch != null) navigator.geolocation.clearWatch(watch); dot?.remove(); };
  }, [ctx, showsUserLocation]);

  useImperativeHandle(ref, () => {
    const when = (f: (m: any) => void) => { const m = mapRef.current; if (m) f(m); else queue.current.push(f); };
    return {
      getCamera: async (): Promise<Camera> => {
        const m = mapRef.current; if (!m) return {};
        const c = m.getCenter();
        return { center: { latitude: c.lat, longitude: c.lng }, heading: (m.getBearing() + 360) % 360, pitch: m.getPitch(), zoom: m.getZoom() + 1, altitude: 0 };
      },
      setCamera: (c: Camera) => when(m => m.jumpTo(camOptions(c))),
      animateCamera: (c: Camera, o?: { duration?: number }) => when(m => m.easeTo({ ...camOptions(c), duration: o?.duration ?? 500 })),
      animateToRegion: (r: Region, duration = 500) => when(m => m.fitBounds(regionBounds(r), { duration, padding: 0 })),
      fitToCoordinates: (coords: LL[], o?: { edgePadding?: { top: number; right: number; bottom: number; left: number }; animated?: boolean }) => when(m => {
        if (!coords?.length) return;
        let w = 180, s = 90, e = -180, n = -90;
        for (const c of coords) { w = Math.min(w, c.longitude); e = Math.max(e, c.longitude); s = Math.min(s, c.latitude); n = Math.max(n, c.latitude); }
        const el = m.getContainer(); const p = o?.edgePadding ?? { top: 0, right: 0, bottom: 0, left: 0 };
        // padding larger than the box would leave no room at all
        const fits = p.left + p.right < el.clientWidth * 0.8 && p.top + p.bottom < el.clientHeight * 0.8;
        m.fitBounds([[w, s], [e, n]], { padding: fits ? p : 20, animate: o?.animated !== false, duration: 400, maxZoom: 17, bearing: m.getBearing() });
      }),
      fitToElements: () => {},
      pointForCoordinate: async (c: LL) => { const m = mapRef.current; if (!m) return { x: 0, y: 0 }; const p = m.project(lngLat(c)); return { x: p.x, y: p.y }; },
      coordinateForPoint: async (p: { x: number; y: number }) => { const m = mapRef.current; if (!m) return { latitude: 0, longitude: 0 }; return toLL(m.unproject([p.x, p.y])); },
      getMapBoundaries: async () => { const m = mapRef.current; const b = m.getBounds(); return { northEast: toLL(b.getNorthEast()), southWest: toLL(b.getSouthWest()) }; },
    };
  }, [ctx]);

  return (
    <View style={style} onLayout={onLayout} accessibilityLabel={accessibilityLabel}>
      <div ref={box} style={{ position: 'absolute', left: 0, top: 0, right: 0, bottom: 0 }} />
      {ctx ? <MapCtx.Provider value={ctx}>{children}</MapCtx.Provider> : null}
    </View>
  );
});

// ── shapes ──
function useShape(make: (c: Ctx, id: string) => string[], update: (c: Ctx, id: string) => void, deps: any[]) {
  const ctx = useContext(MapCtx);
  const id = useRef<string | null>(null);
  useEffect(() => {
    if (!ctx) return;
    const my = ctx.nextId(); id.current = my;
    let layers: string[] = [];
    try { layers = make(ctx, my); } catch (e) { console.warn('[map] shape', e); }
    return () => {
      id.current = null;
      try { for (const l of layers) if (ctx.map.getLayer(l)) ctx.map.removeLayer(l); if (ctx.map.getSource(my)) ctx.map.removeSource(my); } catch { /* the map went first */ }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ctx]);
  useEffect(() => {
    if (!ctx || !id.current) return;
    try { update(ctx, id.current); } catch { /* the map went first */ }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
}

const line = (coords: LL[]) => ({ type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: (coords ?? []).map(lngLat) } });
const area = (coords: LL[]) => {
  const ring = (coords ?? []).map(lngLat);
  if (ring.length && (ring[0][0] !== ring[ring.length - 1][0] || ring[0][1] !== ring[ring.length - 1][1])) ring.push(ring[0]);
  return { type: 'Feature', properties: {}, geometry: { type: 'Polygon', coordinates: [ring] } };
};
const CLEAR = 'rgba(0,0,0,0)';
function linePaint(color: string | undefined, width: number | undefined, dash: number[] | undefined) {
  const w = Math.max(0.5, width ?? 1);
  const p: any = { 'line-color': color ?? '#000000', 'line-width': w };
  if (dash?.length) p['line-dasharray'] = dash.map(d => Math.max(0.1, d / w));
  return p;
}
function setLine(c: Ctx, layer: string, color: string | undefined, width: number | undefined, dash: number[] | undefined) {
  const p = linePaint(color, width, dash);
  c.map.setPaintProperty(layer, 'line-color', p['line-color']);
  c.map.setPaintProperty(layer, 'line-width', p['line-width']);
  c.map.setPaintProperty(layer, 'line-dasharray', p['line-dasharray'] ?? undefined);
}

export function Polyline({ coordinates, strokeColor, strokeWidth, lineDashPattern, lineCap }: any) {
  const key = JSON.stringify([coordinates, strokeColor, strokeWidth, lineDashPattern]);
  useShape(
    (c, id) => {
      c.map.addSource(id, { type: 'geojson', data: line(coordinates) });
      c.map.addLayer({ id: `${id}-l`, type: 'line', source: id, layout: { 'line-cap': lineCap === 'round' ? 'round' : lineCap === 'square' ? 'square' : 'butt', 'line-join': 'round' }, paint: linePaint(strokeColor, strokeWidth, lineDashPattern) });
      return [`${id}-l`];
    },
    (c, id) => { c.map.getSource(id)?.setData(line(coordinates)); setLine(c, `${id}-l`, strokeColor, strokeWidth, lineDashPattern); },
    [key],
  );
  return null;
}

function AreaShape({ feature, fillColor, strokeColor, strokeWidth, sig }: { feature: any; fillColor?: string; strokeColor?: string; strokeWidth?: number; sig: string }) {
  useShape(
    (c, id) => {
      c.map.addSource(id, { type: 'geojson', data: feature });
      c.map.addLayer({ id: `${id}-f`, type: 'fill', source: id, paint: { 'fill-color': fillColor ?? CLEAR, 'fill-antialias': false } });
      c.map.addLayer({ id: `${id}-l`, type: 'line', source: id, layout: { 'line-join': 'round' }, paint: linePaint(strokeWidth === 0 ? CLEAR : strokeColor, strokeWidth, undefined) });
      return [`${id}-f`, `${id}-l`];
    },
    (c, id) => {
      c.map.getSource(id)?.setData(feature);
      c.map.setPaintProperty(`${id}-f`, 'fill-color', fillColor ?? CLEAR);
      setLine(c, `${id}-l`, strokeWidth === 0 ? CLEAR : strokeColor, strokeWidth, undefined);
    },
    [sig],
  );
  return null;
}

export function Polygon({ coordinates, fillColor, strokeColor, strokeWidth }: any) {
  const sig = JSON.stringify([coordinates, fillColor, strokeColor, strokeWidth]);
  const feature = useMemo(() => area(coordinates), [sig]); // eslint-disable-line react-hooks/exhaustive-deps
  return <AreaShape feature={feature} fillColor={fillColor} strokeColor={strokeColor} strokeWidth={strokeWidth} sig={sig} />;
}

// a circle given in metres on the ground
export function Circle({ center, radius, fillColor, strokeColor, strokeWidth }: any) {
  const sig = JSON.stringify([center, radius, fillColor, strokeColor, strokeWidth]);
  const feature = useMemo(() => {
    const R = 6371008.8, lat = (center.latitude * Math.PI) / 180, lng = (center.longitude * Math.PI) / 180, d = (radius ?? 0) / R;
    const ring: LL[] = [];
    for (let i = 0; i < 72; i++) {
      const b = (i / 72) * 2 * Math.PI;
      const la = Math.asin(Math.sin(lat) * Math.cos(d) + Math.cos(lat) * Math.sin(d) * Math.cos(b));
      const lo = lng + Math.atan2(Math.sin(b) * Math.sin(d) * Math.cos(lat), Math.cos(d) - Math.sin(lat) * Math.sin(la));
      ring.push({ latitude: (la * 180) / Math.PI, longitude: (lo * 180) / Math.PI });
    }
    return area(ring);
  }, [sig]); // eslint-disable-line react-hooks/exhaustive-deps
  return <AreaShape feature={feature} fillColor={fillColor} strokeColor={strokeColor} strokeWidth={strokeWidth} sig={sig} />;
}

// ── markers ──
function pinSvg(color: string): string {
  return `<svg width="26" height="36" viewBox="0 0 26 36" xmlns="http://www.w3.org/2000/svg"><path d="M13 0C5.8 0 0 5.8 0 13c0 9.5 13 23 13 23s13-13.5 13-23C26 5.8 20.2 0 13 0z" fill="${color}" stroke="rgba(0,0,0,.45)" stroke-width="1"/><circle cx="13" cy="13" r="4.5" fill="rgba(0,0,0,.35)"/></svg>`;
}

export function Marker(props: any) {
  const { coordinate, anchor, children, onPress, draggable, onDrag, onDragStart, onDragEnd, pinColor, title, description, opacity, zIndex, accessibilityLabel } = props;
  const ctx = useContext(MapCtx);
  const own = React.Children.count(children) > 0;
  const [el, setEl] = useState<HTMLDivElement | null>(null);
  const marker = useRef<any>(null);
  const cb = useRef<any>({}); cb.current = { onPress, onDrag, onDragStart, onDragEnd, title, description };

  useEffect(() => {
    if (!ctx) return;
    const outer = document.createElement('div');
    outer.className = 'pf-marker';
    const inner = document.createElement('div');
    outer.appendChild(inner);
    const m = new ctx.gl.Marker({ element: outer, anchor: 'top-left', draggable: !!draggable }).setLngLat(lngLat(coordinate)).addTo(ctx.map);
    marker.current = m;
    const ev = () => { const p = m.getLngLat(); return { nativeEvent: { coordinate: toLL(p) } }; };
    let pop: any = null;
    outer.addEventListener('click', e => {
      e.stopPropagation();
      cb.current.onPress?.(ev());
      if (cb.current.title && !pop) {
        pop = new ctx.gl.Popup({ closeButton: false, offset: 38, className: 'pf-pop' })
          .setLngLat(m.getLngLat()).setText([cb.current.title, cb.current.description].filter(Boolean).join(' · ')).addTo(ctx.map);
        pop.on('close', () => { pop = null; });
      }
    });
    m.on('dragstart', () => cb.current.onDragStart?.(ev()));
    m.on('drag', () => cb.current.onDrag?.(ev()));
    m.on('dragend', () => cb.current.onDragEnd?.(ev()));
    setEl(inner);
    return () => { pop?.remove(); m.remove(); marker.current = null; setEl(null); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ctx]);

  useEffect(() => { marker.current?.setLngLat(lngLat(coordinate)); }, [coordinate?.latitude, coordinate?.longitude, el]);
  useEffect(() => { marker.current?.setDraggable(!!draggable); }, [draggable, el]);
  useEffect(() => {
    if (!el) return;
    const ax = anchor?.x ?? 0.5, ay = anchor?.y ?? 1;
    el.style.transform = `translate(${-ax * 100}%, ${-ay * 100}%)`;
    el.style.opacity = opacity == null ? '' : String(opacity);
    const outer = el.parentElement!;
    outer.style.zIndex = zIndex == null ? '' : String(zIndex);
    if (title || accessibilityLabel) outer.title = String(title ?? accessibilityLabel); else outer.removeAttribute('title');
    if (accessibilityLabel) outer.setAttribute('aria-label', accessibilityLabel);
    if (!own) el.innerHTML = pinSvg(pinColor ?? '#E5484D');
  }, [el, anchor?.x, anchor?.y, opacity, zIndex, title, accessibilityLabel, own, pinColor]);

  return el && own ? createPortal(children, el) : null;
}

export function Callout({ children }: any) { return children ?? null; }

export default MapView;
