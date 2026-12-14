import { BaseEdge, getBezierPath, type EdgeProps } from '@xyflow/react';
import { memo } from 'react';

const TransferEdge = ({ id, sourceX, sourceY, targetX, targetY, sourcePosition, targetPosition, data }: EdgeProps<any>) => {
  const [edgePath] = getBezierPath({ sourceX, sourceY, sourcePosition, targetX, targetY, targetPosition });
  
  const isHighRisk = (data as any)?.isHighRisk || (data as any)?.label === 'source';
  const strokeColor = isHighRisk ? '#EF4444' : '#00E5FF';
  const markerId = `arrow-transfer-${id}`;
  const filterId = `glow-transfer-${id}`;

  return (
    <>
      <defs>
        <filter id={filterId} x="-50%" y="-50%" width="200%" height="200%">
          <feGaussianBlur stdDeviation="3" result="blur" />
          <feMerge>
            <feMergeNode in="blur" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
        <marker id={markerId} markerWidth="10" markerHeight="10" refX="7" refY="3" orient="auto" markerUnits="strokeWidth">
          <path d="M0,0 L0,6 L8,3 z" fill={strokeColor} />
        </marker>
      </defs>
      
      {/* Background glow */}
      <path d={edgePath} fill="none" stroke={strokeColor} strokeWidth={5} strokeOpacity={0.3} filter={`url(#${filterId})`} />
      
      {/* Animated foreground */}
      <BaseEdge
        id={id}
        path={edgePath}
        markerEnd={`url(#${markerId})`}
        style={{
          stroke: strokeColor,
          strokeWidth: 2,
          strokeDasharray: '6 6',
          animation: 'dashdraw 1s linear infinite',
        }}
      />
    </>
  );
};

export default memo(TransferEdge);
