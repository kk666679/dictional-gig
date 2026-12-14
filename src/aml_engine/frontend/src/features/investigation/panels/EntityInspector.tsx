import { useGraphStore } from '../../../stores/graphStore';
import { X, AlertTriangle, ShieldCheck, Link2, FileText, Network } from 'lucide-react';

export const EntityInspector = () => {
  const selectedNodeId = useGraphStore((s) => s.selectedNodeId);
  const nodes = useGraphStore((s) => s.nodes);
  const setSelectedNodeId = useGraphStore((s) => s.setSelectedNodeId);

  const selectedNode = nodes.find((n) => n.id === selectedNodeId);

  if (!selectedNode) {
    return (
      <div className="flex flex-col items-center justify-center p-6 text-center h-full">
        <Network size={32} className="text-aml-muted mb-3 opacity-50" />
        <p className="text-xs text-aml-muted">Select a node on the canvas to view entity intelligence.</p>
      </div>
    );
  }

  const { data } = selectedNode;
  const isHighRisk = data.isHighRisk;
  const riskScore = data.riskScore || 0;

  return (
    <div className="flex flex-col flex-1 h-full overflow-y-auto">
      <div className="p-4 border-b border-aml-border flex justify-between items-start">
        <div>
          <h3 className="text-sm font-bold text-white break-all">{data.label}</h3>
          <p className="text-[10px] text-aml-muted uppercase tracking-wider mt-0.5">{data.kind || 'Entity'}</p>
        </div>
        <button onClick={() => setSelectedNodeId(null)} className="text-aml-muted hover:text-white transition-colors">
          <X size={16} />
        </button>
      </div>

      <div className="p-4 space-y-5">
        {/* Risk Score Card */}
        <div className={`p-3 rounded-lg border flex items-center justify-between ${
          isHighRisk 
            ? 'bg-aml-danger/10 border-aml-danger/30 text-aml-danger' 
            : riskScore >= 60 
              ? 'bg-aml-warning/10 border-aml-warning/30 text-aml-warning' 
              : 'bg-aml-success/10 border-aml-success/30 text-aml-success'
        }`}>
          <div>
            <p className="text-[10px] uppercase opacity-70 tracking-wider">Risk Score</p>
            <p className="text-2xl font-bold font-mono">{riskScore}</p>
          </div>
          {isHighRisk ? <AlertTriangle size={24} /> : <ShieldCheck size={24} />}
        </div>

        {/* Metadata */}
        <div>
          <h4 className="text-[10px] text-aml-muted uppercase tracking-wider mb-2 flex items-center gap-1">
            <Link2 size={10} /> Metadata
          </h4>
          <div className="bg-aml-bg border border-aml-border rounded-lg p-3 space-y-2 text-xs">
            <div className="flex justify-between">
              <span className="text-aml-muted">Node ID</span>
              <span className="text-white font-mono text-[10px] break-all text-right">{selectedNode.id}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-aml-muted">Entity ID</span>
              <span className="text-aml-cyan font-mono text-[10px]">{data.entityId || 'N/A'}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-aml-muted">Type</span>
              <span className="text-white capitalize">{data.kind || 'Unknown'}</span>
            </div>
          </div>
        </div>

        {/* Actions */}
        <div className="space-y-2">
          <button className="w-full bg-aml-panelHover border border-aml-border text-white text-xs py-2 rounded hover:border-aml-cyan transition-colors flex items-center justify-center gap-2">
            <FileText size={14} /> Generate Report
          </button>
        </div>
      </div>
    </div>
  );
};
