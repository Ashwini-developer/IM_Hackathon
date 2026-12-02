import { readCsv } from './csv.js';
import type { Evidence } from './types.js';

async function first(file:string, key:string, value:string) { const rows=await readCsv<Record<string,string>>(file); return rows.find(r=>r[key]===value) ?? {} }
export async function investigateInvoice(invoiceId:string):Promise<Evidence> {
  const disputeRows=await readCsv<Record<string,string>>('disputes.csv');
  const disputeRow=disputeRows.find(r=>r.invoice_id===invoiceId);
  if(!disputeRow) throw new Error('Invoice dispute not found');
  const dispute={invoice_id:disputeRow.invoice_id,customer_id:disputeRow.customer_id,reason_code:disputeRow.reason_code,status:disputeRow.status,lock_status:disputeRow.lock_status,currency:disputeRow.currency,exposure_usd:Number(disputeRow.exposure_usd)};
  return {dispute,invoice:await first('invoices.csv','invoice_id',invoiceId),pricing:await first('pricing.csv','invoice_id',invoiceId),rebate:await first('rebates.csv','invoice_id',invoiceId),vendorDeal:await first('vendor_deals.csv','invoice_id',invoiceId),billingRule:await first('billing_rules.csv','invoice_id',invoiceId),change:await first('microservice_changes.csv','invoice_id',invoiceId),jira:await first('jira_evidence.csv','invoice_id',invoiceId)};
}
