import type { ReactNode } from 'react'
import { Shield } from 'lucide-react'
import { Card, CardContent } from '@/components/ui/card'
import { assertSafeComplianceTerm } from '@/lib/terminology'

export function GuidanceBanner({ title = 'Human review required', children }: { title?: string; children: ReactNode }) {
  assertSafeComplianceTerm(title, 'GuidanceBanner.title')
  if (typeof children === 'string') assertSafeComplianceTerm(children, 'GuidanceBanner.children')
  return (
    <Card className="border-amber-500/25 bg-amber-500/5">
      <CardContent className="p-3 flex items-start gap-2 text-amber-800 dark:text-amber-200">
        <Shield size={15} className="mt-0.5 shrink-0" />
        <div className="min-w-0">
          <div className="text-[11px] font-semibold uppercase tracking-wide">{title}</div>
          <div className="mt-1 text-[11px] leading-relaxed opacity-90">{children}</div>
        </div>
      </CardContent>
    </Card>
  )
}
