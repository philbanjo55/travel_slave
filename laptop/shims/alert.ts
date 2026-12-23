// Web stand-in for React Native's Alert (laptop version).
// react-native-web's own Alert.alert does nothing at all, so every "Save this framing?",
// "Delete?" and error message of the app would be silent and nothing behind one could
// be done. This draws the same pop-up in the app's dark look: title, message, buttons.
// As on the phone: a click outside (or Esc) closes it without choosing, unless the
// caller said cancelable: false.
type Button = { text?: string; onPress?: (value?: string) => void; style?: 'default' | 'cancel' | 'destructive'; isPreferred?: boolean };
type Options = { cancelable?: boolean; onDismiss?: () => void };

const queue: (() => void)[] = [];
let showing = false;

function next() {
  const f = queue.shift();
  if (f) f(); else showing = false;
}

function show(title?: string | null, message?: string | null, buttons?: Button[], options?: Options) {
  if (typeof document === 'undefined') return;
  const list: Button[] = buttons && buttons.length ? buttons : [{ text: 'OK' }];
  const veil = document.createElement('div');
  veil.setAttribute('role', 'alertdialog');
  veil.setAttribute('aria-modal', 'true');
  veil.setAttribute('aria-label', String(title ?? message ?? 'Message'));
  veil.style.cssText = 'position:fixed;left:0;top:0;right:0;bottom:0;z-index:2147483000;background:rgba(0,0,0,.62);display:flex;align-items:center;justify-content:center;font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif';
  const card = document.createElement('div');
  card.style.cssText = 'background:#161616;border:1px solid #2e2e2e;border-radius:14px;padding:22px 22px 16px;width:min(440px,calc(100vw - 48px));max-height:calc(100vh - 80px);overflow:auto;box-shadow:0 18px 60px rgba(0,0,0,.6)';
  if (title) {
    const h = document.createElement('div');
    h.textContent = String(title);
    h.style.cssText = 'color:#fff;font-size:17px;font-weight:600;line-height:1.3;margin-bottom:8px';
    card.appendChild(h);
  }
  if (message) {
    const p = document.createElement('div');
    p.textContent = String(message);
    p.style.cssText = 'color:#b8b8b8;font-size:14px;line-height:1.45;white-space:pre-wrap;overflow-wrap:anywhere';
    card.appendChild(p);
  }
  const row = document.createElement('div');
  const stacked = list.length > 2 || list.some(b => (b.text ?? '').length > 18);
  row.style.cssText = `display:flex;gap:8px;margin-top:18px;${stacked ? 'flex-direction:column' : 'flex-direction:row;justify-content:flex-end'}`;
  const close = (after?: () => void) => {
    document.removeEventListener('keydown', onKey, true);
    veil.remove();
    try { after?.(); } finally { next(); }
  };
  // the main choice: the caller's preferred button, else the last one that is not Cancel
  const main = list.find(b => b.isPreferred) ?? [...list].reverse().find(b => b.style !== 'cancel') ?? list[list.length - 1];
  for (const b of list) {
    const el = document.createElement('button');
    el.type = 'button';
    el.textContent = b.text ?? 'OK';
    const filled = b === main && b.style !== 'destructive';
    el.style.cssText = `appearance:none;cursor:pointer;border-radius:9px;padding:10px 16px;font:600 14px system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;min-width:88px;text-align:center;`
      + (filled ? 'background:#fff;color:#000;border:1px solid #fff'
        : b.style === 'destructive' ? 'background:transparent;color:#ff6b6b;border:1px solid #5a2a2a'
          : 'background:transparent;color:#e6e6e6;border:1px solid #3a3a3a');
    el.addEventListener('click', e => { e.stopPropagation(); close(() => b.onPress?.()); });
    row.appendChild(el);
  }
  card.appendChild(row);
  card.addEventListener('click', e => e.stopPropagation());
  veil.appendChild(card);
  const dismiss = () => { if (options?.cancelable === false) return; close(() => options?.onDismiss?.()); };
  veil.addEventListener('click', dismiss);
  function onKey(e: KeyboardEvent) { if (e.key === 'Escape') { e.stopPropagation(); dismiss(); } }
  document.addEventListener('keydown', onKey, true);
  document.body.appendChild(veil);
  (row.lastElementChild as HTMLElement | null)?.focus?.();
}

class Alert {
  static alert(title?: string | null, message?: string | null, buttons?: Button[], options?: Options) {
    const run = () => { showing = true; show(title, message, buttons, options); };
    if (showing) queue.push(run); else run();
  }
  // iOS only on the phone; the app does not use it
  static prompt() {}
}

export default Alert;
