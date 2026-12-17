import { AlertTriangle, ShieldCheck } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import type { DueDiligenceState, ScreeningResults, UserRole, ComplianceStage } from '@/types/aml'
import { assertSafeComplianceTerm } from '@/lib/terminology'

export interface ConfirmationGateProps {
  entityId: string
  userRole: UserRole | string | null | undefined;
  complianceStage: ComplianceStage | string | null | undefined;
  dueDiligence: DueDiligenceState | null | undefined;
  screening: ScreeningResults | null | undefined;
  corroborationReference: string;
  onCorroborationReferenceChange: (v: string) => void;
  onSubmit: () => void;
  isSubmitting?: boolean;
  // Backend-provided evidence that STR was filed. Frontend cannot infer this.
  strFiledConfirmedByBackend?: boolean;
}

function hasUnclearedHits(screening: ScreeningResults | null | undefined): boolean {
  if (!screening) return true;
  const groups = [screening.sanctions, screening.pep, screening.litigation, screening.bankruptcy, screening.adverse_media];
  return groups.some((hits) => (hits || []).some((h) => h.status === 'uncleared'));
}

function ddComplete(dd: DueDiligenceState | null | undefined): boolean {
  if (!dd || dd.tier !== 'EDD') return false;
  if (!dd.completed_at) return false;
  return (dd.items || []).length > 0 && dd.items.every((i) => i.status === 'completed' || i.status === 'not_applicable');
}

export function ConfirmationGate(props: ConfirmationGateProps) {
  const role = String(props.userRole || '').toLowerCase();
  const stage = String(props.complianceStage || '').toLowerCase();
  const isAuthorizedRole = role === 'compliance_officer' || role === 'admin';
  const corroborationOk = props.corroborationReference.trim().length >= 4;
  const ddOk = ddComplete(props.dueDiligence);
  const noUncleared = !hasUnclearedHits(props.screening);
  const strFiled = Boolean(props.strFiledConfirmedByBackend) && stage === 'str_filed';
  const canSubmit = isAuthorizedRole && ddOk && strFiled && noUncleared && corroborationOk && !props.isSubmitting;

  const label = 'Record corroborated adverse finding';
  assertSafeComplianceTerm(label, 'ConfirmationGate.label');

  return (
    <Card className="border-red-500/30 bg-red-500/5">
      <CardHeader className="pb-2">
        <CardTitle className="text-sm flex items-center gap-2 text-red-700 dark:text-red-300">
          <ShieldCheck size={16} />
          {label}
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-3 text-[12px]">
        <p className="text-slate-700 dark:text-slate-300">
          This action records a human compliance determination. Backend validation is authoritative; this control prevents incomplete submissions.
        </p>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
          {[
            ['Authorized compliance role', isAuthorizedRole],
            ['EDD completed (all items completed or N/A)', ddOk],
            ['Compliance stage is STR filed (backend-confirmed)', strFiled],
            ['No uncleared sanctions/PEP/litigation/bankruptcy/adverse media hits', noUncleared],
            ['Corroboration reference (min 4 chars)', corroborationOk],
          ].map(([name, ok]) => (
            <div key={String(name)} className={cn('rounded-md border px-2 py-1.5 flex items-center gap-2', ok ? 'border-emerald-500/30 bg-emerald-500/5 text-emerald-700 dark:text-emerald-300' : 'border-amber-500/30 bg-amber-500/5 text-amber-700 dark:text-amber-300')}>
              <span className="font-mono text-[10px]">{ok ? 'PASS' : 'BLOCK'}</span>
              <span>{name as string}</span>
            </div>
          ))}
        </div>
        <label className="block">
          <span className="text-[11px] text-slate-600 dark:text-slate-400">Corroboration reference (case/report/authority reference)</span>
          <input
            value={props.corroborationReference}
            onChange={(e) => props.onCorroborationReferenceChange(e.target.value)}
            className="mt-1 h-9 w-full rounded-md border border-slate-200 dark:border-slate-700 bg-white dark:bg-[#0a1220] px-3 text-sm"
            placeholder="Enter corroboration reference"
          />
        </label>
        {!noUncleared && (
          <div className="flex items-start gap-2 text-amber-700 dark:text-amber-300">
            <AlertTriangle size={14} className="mt-0.5" />
            <span>Uncleared screening hits remain. Resolve or document clearance before recording an adverse finding.</span>
          </div>
        )}
        <div className="flex items-center gap-3 flex-wrap">
          <Button disabled={!canSubmit} onClick={props.onSubmit} className="bg-red-600 hover:bg-red-500 text-white disabled:opacity-50">
            {props.isSubmitting ? 'Recording...' : label}
          </Button>
          <p className="text-[11px] text-slate-500 dark:text-slate-400">
            This does not itself add to any external blacklist — that is a separate, manually reviewed action.
          </p>
        </div>
      </CardContent>
    </Card>
  )
}
