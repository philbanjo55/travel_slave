import { createClient } from 'jsr:@supabase/supabase-js@2';
import Anthropic from 'npm:@anthropic-ai/sdk';

// BAND READ (one-off backfill, 17 Dec 2026, streak look on the test lane; nothing live reads it)
// Reads the free-text notes Claude already wrote for Teton camera pictures (webcam_frames.label_note,
// webcam_history_labels.note) and fills band_below_tops: a band / layer of cloud lies across the slopes
// below the summits while the tops show. Text only, no pictures. Claude Opus 5.5, effort low, structured output.
// Guarded by a token kept in band_read_token (service role only). Cost logged to claude_usage (fn 'band-read');
// stops at $5 for this backfill or when the month's spend would pass $185. Deployed only for the backfill.
const MODEL = 'claude-opus-5-5';
const IN_USD = 4 / 1e6, OUT_USD = 20 / 1e6, CR_USD = 0.2 / 1e6, CW_USD = 5 / 1e6;
const BACKFILL_CAP = 5, MONTH_STOP = 185;

const SYSTEM = `You read short notes that describe webcam pictures of the Teton Range (Wyoming) and its valley, and answer one question per note.
band: true when the note says a band, layer, bank, belt, streak, ribbon, deck or sheet of cloud (or mist / fog lying on the mountains) sits across the mountainsides, flanks, slopes or mid-levels of the range BELOW the summits, while the summits or tops can be seen above it (or the band is described as below the peaks / lower slopes / partway up).
band: false when the note says nothing like that, including: cloud only on, touching, capping or above the summits; clear sky; haze only; fog only on the valley floor or over the river / town (not lying on the mountains); blowing snow or snow plumes; cloud hiding the tops; low cloud with no tops visible.
Judge only from the words. Answer every note, using its number.`;
const SCHEMA = { type: 'object', additionalProperties: false, required: ['items'], properties: {
  items: { type: 'array', items: { type: 'object', additionalProperties: false, required: ['i', 'band'],
    properties: { i: { type: 'integer' }, band: { type: 'boolean' } } } } } };

const json = (o: unknown, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { 'content-type': 'application/json' } });

Deno.serve(async (req) => {
  try {
    const body = await req.json().catch(() => ({}));
    const sb = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!);
    const { data: tok } = await sb.from('band_read_token').select('token').eq('id', 1).single();
    if (!tok?.token || req.headers.get('x-band-token') !== tok.token) return json({ ok: false, error: 'no' }, 403);
    const table = body.table === 'history' ? 'history' : 'frames';
    const size = Math.min(120, Math.max(5, Number(body.size ?? 80)));
    const batches = Math.min(6, Math.max(1, Number(body.batches ?? 2)));
    const dry = !!body.dry;
    const claude = new Anthropic({ apiKey: Deno.env.get('ANTHROPIC_API_KEY')! });
    const out: any[] = [];
    for (let b = 0; b < batches; b++) {
      const { data: used } = await sb.from('claude_usage').select('cost_usd').eq('fn', 'band-read');
      const spentHere = (used ?? []).reduce((s: number, r: any) => s + Number(r.cost_usd), 0);
      const { data: month } = await sb.rpc('claude_spend_month');
      if (spentHere >= BACKFILL_CAP || Number(month ?? 0) + 0.2 >= MONTH_STOP) { out.push({ stop: 'cap', spentHere, month }); break; }
      let rows: any[] = [];
      if (table === 'frames') {
        const { data, error } = await sb.from('webcam_frames').select('id, camera_code, label_note, webcam_cameras!inner(votes)')
          .like('camera_code', 'GT-%').eq('webcam_cameras.votes', true).eq('hills_visible', true).is('band_below_tops', null)
          .not('label_note', 'is', null).neq('label_note', '').order('captured_at').limit(size);
        if (error) throw error;
        rows = (data ?? []).map((r: any) => ({ key: r.id, note: r.label_note }));
      } else {
        const { data, error } = await sb.from('webcam_history_labels').select('camera_code, taken_at, note')
          .like('camera_code', 'GT-%').eq('hills_visible', true).is('band_below_tops', null)
          .not('note', 'is', null).neq('note', '').order('taken_at').limit(size);
        if (error) throw error;
        rows = (data ?? []).map((r: any) => ({ key: [r.camera_code, r.taken_at], note: r.note }));
      }
      if (!rows.length) { out.push({ done: true }); break; }
      const text = rows.map((r, i) => `[${i + 1}] ${String(r.note).replace(/\s+/g, ' ').slice(0, 600)}`).join('\n');
      const msg: any = await claude.beta.messages.create({
        model: MODEL, max_tokens: 16000, betas: ['server-side-fallback-2026-07-01'], fallbacks: 'default',
        output_config: { effort: 'low', format: { type: 'json_schema', schema: SCHEMA } },
        system: SYSTEM, messages: [{ role: 'user', content: `${rows.length} notes:\n${text}` }],
      } as any);
      const u = msg.usage ?? {};
      const cost = (u.input_tokens ?? 0) * IN_USD + (u.output_tokens ?? 0) * OUT_USD + (u.cache_read_input_tokens ?? 0) * CR_USD + (u.cache_creation_input_tokens ?? 0) * CW_USD;
      await sb.from('claude_usage').insert({ fn: 'band-read', purpose: 'band_backfill_' + table, model: msg.model,
        input_tokens: u.input_tokens ?? 0, output_tokens: u.output_tokens ?? 0, cache_write_tokens: u.cache_creation_input_tokens ?? 0,
        cache_read_tokens: u.cache_read_input_tokens ?? 0, cost_usd: Math.round(cost * 1e5) / 1e5 });
      if (msg.stop_reason === 'refusal') throw new Error('refused');
      const t = msg.content.find((c: any) => c.type === 'text')?.text;
      if (!t) throw new Error('no text: ' + msg.stop_reason);
      const items: { i: number; band: boolean }[] = JSON.parse(t).items ?? [];
      const ans = new Map(items.map(x => [x.i, x.band]));
      let n = 0, nb = 0, miss = 0;
      for (let i = 0; i < rows.length; i++) {
        const v = ans.get(i + 1);
        if (typeof v !== 'boolean') { miss++; continue; }
        n++; if (v) nb++;
        if (dry) continue;
        const q = table === 'frames'
          ? sb.from('webcam_frames').update({ band_below_tops: v }).eq('id', rows[i].key)
          : sb.from('webcam_history_labels').update({ band_below_tops: v }).eq('camera_code', rows[i].key[0]).eq('taken_at', rows[i].key[1]);
        const { error } = await q; if (error) throw error;
      }
      out.push({ rows: rows.length, n, band: nb, miss, cost: Math.round(cost * 1e4) / 1e4,
        sample: dry ? rows.slice(0, 40).map((r, i) => ({ band: ans.get(i + 1), note: r.note })) : undefined });
      if (dry) break;
    }
    return json({ ok: true, table, out });
  } catch (e) { return json({ ok: false, error: String(e).slice(0, 500) }, 500); }
});
