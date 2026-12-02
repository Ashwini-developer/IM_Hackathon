import { describe, it, expect } from 'vitest';
import { determineRoute } from './governance.js';
const evidence = (exposure, defect) => ({ dispute: { exposure_usd: exposure }, change: { code_defect: defect } });
describe('governance routing', () => { it('routes code defects to Engineering first', () => expect(determineRoute(evidence(1500, 'true'))).toBe('ENGINEERING')); it('routes exposure >= 5000 to Controller', () => expect(determineRoute(evidence(5000, 'false'))).toBe('CONTROLLER')); it('routes exposure below 5000 to Finance', () => expect(determineRoute(evidence(4999, 'false'))).toBe('FINANCE')); });
