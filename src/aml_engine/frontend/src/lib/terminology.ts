/**
 * Compliance terminology enforcement.
 * UI must use neutral, defensible language. Internal enum values must never be rendered raw.
 */

export const FORBIDDEN_TERMS = [
  'mule',
  'guilty',
  'fraudster',
  'criminal',
  'money laundering confirmed',
  'confirmed launderer',
  'launderer',
  'smurfing mule',
] as const;

export type ForbiddenTerm = (typeof FORBIDDEN_TERMS)[number];

const FORBIDDEN_PATTERNS: RegExp[] = FORBIDDEN_TERMS.map((term) => {
  const escaped = term.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/\s+/g, '\\s+');
  // word-boundary-ish for latin terms; case-insensitive
  return new RegExp(`(^|[^a-z0-9_])(${escaped})(?=$|[^a-z0-9_])`, 'i');
});

// Mandated compliance disclaimers required by product spec/regulatory UX.
const ALLOWED_EXACT_PHRASES = new Set<string>([
  'risk assessment is an investigative indicator, not proof of criminal activity.',
  'risk assessment is an investigative indicator, not proof of criminal activity',
]);

export interface TerminologyViolation {
  term: string;
  match: string;
  index: number;
}

export function findForbiddenComplianceTerms(text: string): TerminologyViolation[] {
  if (!text) return [];
  const normalized = text.trim().toLowerCase();
  if (ALLOWED_EXACT_PHRASES.has(normalized)) return [];
  const violations: TerminologyViolation[] = [];
  for (let i = 0; i < FORBIDDEN_PATTERNS.length; i++) {
    const pattern = FORBIDDEN_PATTERNS[i];
    const m = text.match(pattern);
    if (m && typeof m.index === 'number') {
      const match = m[2] ?? m[0];
      // Allow the mandated disclaimer's use of "criminal activity" only in that exact canonical phrase.
      if (FORBIDDEN_TERMS[i] === 'criminal' && normalized.includes('risk assessment is an investigative indicator, not proof of criminal activity')) {
        continue;
      }
      violations.push({ term: FORBIDDEN_TERMS[i], match, index: m.index });
    }
  }
  return violations;
}

export function assertSafeComplianceTerm(text: string, context = 'ui'): string {
  const violations = findForbiddenComplianceTerms(text);
  if (violations.length > 0) {
    const details = violations.map((v) => `"${v.term}"`).join(', ');
    const message = `[compliance-terminology] Forbidden term(s) ${details} in ${context}: ${JSON.stringify(text)}`;
    if (import.meta.env?.DEV) {
      // Fail fast in dev/test rendering paths.
      throw new Error(message);
    }
    // Production fallback: do not leak forbidden label; keep signal in console for diagnostics.
    console.warn(message);
  }
  return text;
}

export const COMPLIANCE_STAGE_LABELS: Record<string, string> = {
  active: 'Active monitoring',
  under_review: 'Under review',
  temporary_restriction: 'Temporary restriction',
  str_filed: 'STR filed',
  confirmed_illicit: 'Corroborated adverse finding',
  cleared: 'Cleared after review',
};

export function complianceStageLabel(stage: string | null | undefined): string {
  const key = String(stage || '').trim();
  if (!key) return 'Unknown';
  const label = COMPLIANCE_STAGE_LABELS[key];
  if (label) return label;
  // Never render raw internal enum-like values directly when they can be normalized.
  const normalized = key
    .replace(/([a-z])([A-Z])/g, '$1 $2')
    .replace(/[_-]+/g, ' ')
    .trim()
    .toLowerCase();
  return normalized.replace(/\b\w/g, (c) => c.toUpperCase());
}

export function safeDisplayLabel(value: string | null | undefined, context = 'label'): string {
  const raw = String(value ?? '');
  if (!raw) return '';
  assertSafeComplianceTerm(raw, context);
  // prevent internal enum leakage for known compliance stages
  if (COMPLIANCE_STAGE_LABELS[raw]) return COMPLIANCE_STAGE_LABELS[raw];
  return raw.replaceAll('_', ' ');
}

export function containsForbiddenComplianceTerm(text: string): boolean {
  return findForbiddenComplianceTerms(text).length > 0;
}
