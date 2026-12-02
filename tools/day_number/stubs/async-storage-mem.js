// An AsyncStorage that keeps what is saved (memory), for tests of the phone's saved copies.
const m = new Map();
const api = { getItem: async k => (m.has(k) ? m.get(k) : null), setItem: async (k, v) => { m.set(k, String(v)); }, removeItem: async k => { m.delete(k); }, _m: m };
module.exports = { ...api, default: api };
