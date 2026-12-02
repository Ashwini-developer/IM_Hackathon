import express from 'express';
import cors from 'cors';
import { appendFile, readFile } from 'node:fs/promises';
import { readCsv, dataDir } from './csv.js';
import { buildResolution, buildResolutionWithAgents } from './pipeline.js';
import { resolve } from 'node:path';
export const app = express();
app.use(cors());
app.use(express.json());
app.get('/api/health', (_q, r) => r.json({ status: 'ok', mode: 'simulated' }));
app.get('/api/disputes', async (_q, r) => r.json(await readCsv('disputes.csv')));
app.get('/api/disputes/:id/stream', async (q, r) => {
    r.setHeader('Content-Type', 'text/event-stream');
    r.setHeader('Cache-Control', 'no-cache');
    r.setHeader('Connection', 'keep-alive');
    r.flushHeaders();
    try {
        const resolution = await buildResolutionWithAgents(q.params.id, event => {
            r.write(`event: agent\ndata: ${JSON.stringify(event)}\n\n`);
        });
        r.write(`event: complete\ndata: ${JSON.stringify(resolution)}\n\n`);
    }
    catch (error) {
        r.write(`event: error\ndata: ${JSON.stringify({ message: error.message })}\n\n`);
    }
    r.end();
});
app.get('/api/disputes/:id', async (q, r) => { try {
    r.json(await buildResolution(q.params.id));
}
catch (e) {
    r.status(404).json({ error: e.message });
} });
app.post('/api/disputes/:id/investigate', async (q, r) => { try {
    r.json(await buildResolution(q.params.id));
}
catch (e) {
    r.status(404).json({ error: e.message });
} });
app.post('/api/disputes/:id/decisions', async (q, r) => { const id = q.params.id; const { action, role, note, packageVersion } = q.body; if (!['APPROVE', 'REQUEST_REVIEW', 'REJECT'].includes(action))
    return r.status(400).json({ error: 'Invalid decision' }); const stamp = new Date().toISOString(); const decisionId = `AUD-${id.slice(-5)}-${Date.now()}`; const line = `${decisionId},${id},${action},${role},${packageVersion ?? 1},"${(note || '').replaceAll('"', '""')}",Finance Ops User,${stamp}\n`; await appendFile(resolve(dataDir, 'audit_decisions.csv'), line); r.status(201).json({ decisionId, invoiceId: id, action, role, note: note || '', createdAt: stamp, externalWrites: false }); });
app.get('/api/disputes/:id/audit', async (q, r) => { const text = await readFile(resolve(dataDir, 'audit_decisions.csv'), 'utf8'); r.type('text/csv').send(text); });
if (process.env.NODE_ENV !== 'test') {
    const port = Number(process.env.PORT || 3001);
    app.listen(port, () => console.log(`LedgerGuard API listening on ${port}`));
}
