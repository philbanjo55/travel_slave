// Web stand-in for react-native-webview (laptop version): the page runs in an
// iframe on the same site, with the same two-way message door the phone has
// (window.ReactNativeWebView.postMessage out, injectJavaScript in).
import React, { forwardRef, useEffect, useImperativeHandle, useMemo, useRef } from 'react';
import { StyleSheet } from 'react-native';

let seq = 0;

export const WebView = forwardRef<any, any>(function WebView(props, ref) {
  const { source, onMessage, onLoad, onLoadEnd, injectedJavaScript, injectedJavaScriptBeforeContentLoaded, style } = props;
  const frame = useRef<HTMLIFrameElement | null>(null);
  const id = useMemo(() => `pfwv${++seq}`, []);
  const onMsg = useRef(onMessage); onMsg.current = onMessage;

  const html: string | undefined = source?.html;
  const doc = useMemo(() => {
    if (html == null) return undefined;
    const door = `<script>window.ReactNativeWebView={postMessage:function(d){parent.postMessage({__pfwv:${JSON.stringify(id)},data:String(d)},'*')}};${injectedJavaScriptBeforeContentLoaded ?? ''}</script>`;
    const base = source?.baseUrl ? `<base href="${String(source.baseUrl).replace(/"/g, '&quot;')}">` : '';
    const head = base + door;
    if (/<head[^>]*>/i.test(html)) return html.replace(/<head[^>]*>/i, m => m + head);
    if (/<html[^>]*>/i.test(html)) return html.replace(/<html[^>]*>/i, m => m + head);
    return head + html;
  }, [html, id, source?.baseUrl, injectedJavaScriptBeforeContentLoaded]);

  useEffect(() => {
    const h = (e: MessageEvent) => {
      const d: any = e.data;
      if (!d || d.__pfwv !== id) return;
      onMsg.current?.({ nativeEvent: { data: d.data } });
    };
    window.addEventListener('message', h);
    return () => window.removeEventListener('message', h);
  }, [id]);

  const run = (js: string) => {
    const w: any = frame.current?.contentWindow;
    if (!w) return;
    try { w.eval(js); } catch (e) { console.warn('[webview] script failed', e); }
  };
  useImperativeHandle(ref, () => ({
    injectJavaScript: run,
    postMessage: (data: string) => {
      const w: any = frame.current?.contentWindow;
      if (!w) return;
      const ev = new w.MessageEvent('message', { data });
      w.document.dispatchEvent(ev); w.dispatchEvent(ev);
    },
    reload: () => { const f = frame.current; if (f && doc != null) f.srcdoc = doc; },
    stopLoading: () => {}, goBack: () => {}, goForward: () => {}, requestFocus: () => frame.current?.focus(),
  }));

  const flat: any = StyleSheet.flatten(style) ?? {};
  return React.createElement('iframe', {
    ref: frame,
    srcDoc: doc,
    src: doc == null ? source?.uri : undefined,
    allow: 'fullscreen; geolocation; accelerometer; gyroscope',
    onLoad: () => {
      if (injectedJavaScript) run(injectedJavaScript);
      onLoad?.({ nativeEvent: {} }); onLoadEnd?.({ nativeEvent: {} });
    },
    style: { border: 0, width: '100%', height: '100%', display: 'block', backgroundColor: flat.backgroundColor ?? 'transparent', flex: flat.flex, opacity: flat.opacity },
  });
});

export default WebView;
