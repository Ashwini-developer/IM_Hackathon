import type { Evidence, Role } from './types.js';
export function determineRoute(evidence:Evidence):Role { if(evidence.change.code_defect==='true') return 'ENGINEERING'; if(evidence.dispute.exposure_usd>=5000) return 'CONTROLLER'; return 'FINANCE'; }
export function confidence(evidence:Evidence):number { let score=58; if(evidence.billingRule.result==='VARIANCE') score+=15; if(evidence.change.code_defect==='true') score+=12; if(evidence.jira.issue_key) score+=7; return Math.min(score,95); }
