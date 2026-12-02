import { investigateInvoice } from './evidence.js';
import { determineRoute, confidence } from './governance.js';
import type { ResolutionPackage } from './types.js';

export type AgentEvent = {
  agent: 'Investigation Agent' | 'Governance Agent' | 'Resolution Agent';
  stage: 'started' | 'completed';
  message: string;
  progress: number;
};

export type AgentSink = (event: AgentEvent) => void;

const pause = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));

export async function buildResolutionWithAgents(invoiceId: string, emit: AgentSink): Promise<ResolutionPackage> {
  emit({ agent: 'Investigation Agent', stage: 'started', message: 'Loading invoice, pricing, rebate and deal evidence...', progress: 10 });
  await pause(500);
  const evidence = await investigateInvoice(invoiceId);
  emit({ agent: 'Investigation Agent', stage: 'completed', message: `Evidence correlated for ${invoiceId}`, progress: 35 });

  await pause(500);
  emit({ agent: 'Governance Agent', stage: 'started', message: 'Applying deterministic routing and confidence rules...', progress: 55 });
  await pause(500);
  const route = determineRoute(evidence);
  const rootCause = evidence.dispute.reason_code === 'PRICING'
    ? 'Pricing Drift'
    : evidence.dispute.reason_code === 'TAX'
      ? 'Tax Issue'
      : evidence.dispute.reason_code === 'REBATE'
        ? 'Rebate Issue'
        : 'Vendor Deal';
  emit({ agent: 'Governance Agent', stage: 'completed', message: `Governance route: ${route}`, progress: 75 });

  await pause(500);
  emit({ agent: 'Resolution Agent', stage: 'started', message: 'Preparing the human-review resolution package...', progress: 90 });
  await pause(500);
  const proposedAction = route === 'ENGINEERING'
    ? 'Engineering investigation and L3 escalation'
    : route === 'CONTROLLER'
      ? 'Controller approval of financial adjustment'
      : 'Finance adjustment review';

  const resolution: ResolutionPackage = {
    invoiceId,
    stage: 'RESOLUTION',
    rootCause,
    impactedService: evidence.change.service || 'Unknown',
    relatedChange: evidence.change.commit_id || 'No change identified',
    confidence: confidence(evidence),
    route,
    exposureUsd: evidence.dispute.exposure_usd,
    proposedAction,
    evidence,
    auditTrail: [
      'Investigation completed',
      'Governance rules applied',
      'Resolution package prepared; no external writes performed'
    ]
  };

  emit({ agent: 'Resolution Agent', stage: 'completed', message: 'Resolution package ready for human approval', progress: 100 });
  return resolution;
}

export async function buildResolution(invoiceId: string): Promise<ResolutionPackage> {
  return buildResolutionWithAgents(invoiceId, () => undefined);
}
