export type Role = 'FINANCE' | 'CONTROLLER' | 'ENGINEERING';
export interface Dispute { invoice_id: string; customer_id: string; reason_code: string; status: string; lock_status: string; currency: string; exposure_usd: number }
export interface Evidence { dispute: Dispute; invoice: Record<string,string>; pricing: Record<string,string>; rebate: Record<string,string>; vendorDeal: Record<string,string>; billingRule: Record<string,string>; change: Record<string,string>; jira: Record<string,string> }
export interface ResolutionPackage { invoiceId:string; stage:'INVESTIGATION'|'GOVERNANCE'|'RESOLUTION'; rootCause:string; impactedService:string; relatedChange:string; confidence:number; route:Role; exposureUsd:number; proposedAction:string; evidence:Evidencelike; auditTrail:string[] }
type Evidencelike = Evidence;
