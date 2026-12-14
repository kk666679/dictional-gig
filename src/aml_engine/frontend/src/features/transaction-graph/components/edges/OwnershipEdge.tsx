import { BaseEdge, getBezierPath, type EdgeProps } from '@xyflow/react';

export function OwnershipEdge(props: EdgeProps) {
  const { id, sourceX, sourceY, targetX, targetY, sourcePosition, targetPosition, selected } = props;
  const [edgePath] = getBezierPath({ sourceX, sourceY, targetX, targetY, sourcePosition, targetPosition });
  return <BaseEdge id={id} path={edgePath} style={{ stroke: selected ? '#94a3b8' : '#475569', strokeWidth: 1.5, strokeDasharray: '3 3', opacity: 0.8 }} />;
}
