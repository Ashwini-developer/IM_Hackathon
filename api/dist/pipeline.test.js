import { describe, it, expect } from 'vitest';
import { buildResolutionWithAgents } from './pipeline.js';
describe('three-agent pipeline', () => {
    it('produces a resolution and visible agent events', async () => {
        const events = [];
        const result = await buildResolutionWithAgents('INV-20041', event => events.push(event));
        expect(result.route).toBe('ENGINEERING');
        expect(result.rootCause).toBe('Pricing Drift');
        expect(events).toHaveLength(6);
    });
});
