import { Network } from 'lucide-react'

export function NetworkAnalysisView() {
  return (
    <div className="flex flex-col items-center justify-center h-full text-aml-muted">
      <Network size={32} className="mb-2 text-aml-cyan" />
      <div className="text-sm font-semibold text-white">Network Analysis</div>
      <div className="text-xs">Entity relationship graph and flow analysis.</div>
    </div>
  )
}

export default NetworkAnalysisView
