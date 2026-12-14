import { BaseEdge, EdgeLabelRenderer, getBezierPath, type EdgeProps } from '@xyflow/react';
import type { AmlEdgeData } from '../../lib/graph.types';

export function FundFlowEdge(props: EdgeProps) {
  const { id, sourceX, sourceY, targetX, targetY, sourcePosition, targetPosition, data, selected } = props;
  const d = (data || {}) as AmlEdgeData;
  const [edgePath, labelX, labelY] = getBezierPath({ sourceX, sourceY, targetX, targetY, sourcePosition, targetPosition });
  const suspicious = d.suspicious ?? true;
  const stroke = suspicious ? '#ef4444' : '#64748b';
  const width = suspicious ? Math.min(4, 1.5 + ((d.amount || 0) / 2000000)) : 1.5;
  return (
    <>
      <BaseEdge id={id} path={edgePath} style={{ stroke, strokeWidth: width, strokeDasharray: suspicious ? '6 4' : undefined, opacity: selected ? 1 : 0.85, filter: suspicious ? 'drop-shadow(0 0 4px rgba(239,68,68,0.6))' : undefined }} />
      {suspicious && (
        <circle r="3" fill="#f87171">
          <animateMotion dur="2.2s" repeatCount="indefinite" path={edgePath} />
        </circle>
      )}
      {(selected || d.label) && (
        <EdgeLabelRenderer>
          <div style={{ position: 'absolute', transform: `translate(-50%, -50%) translate(${labelX}px,${labelY}px)`, pointerEvents: 'all' }} className="nodrag nopan px-1.5 py-0.5 rounded bg-[#0a0f1c]/90 border border-red-500/30 text-[9px] font-mono text-red-200">
            {d.label || (d.amount ? `$${(d.amount/1000).toFixed(0)}k` : '')}
          </div>
        </EdgeLabelRenderer>
      )}
    </>
  );
}

