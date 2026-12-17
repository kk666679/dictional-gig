import { BaseEdge, getBezierPath, type EdgeProps } from '@xyflow/react';
import { memo } from 'react';

const OwnershipEdge = ({ id, sourceX, sourceY, targetX, targetY, sourcePosition, targetPosition }: EdgeProps<any>) => {
  const [edgePath] = getBezierPath({ sourceX, sourceY, sourcePosition, targetX, targetY, targetPosition });
  
  const strokeColor = '#10B981'; // Emerald Green
  const markerId = `arrow-own-${id}`;
  const filterId = `glow-own-${id}`;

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
        <marker id={markerId} markerWidth="12" markerHeight="12" refX="8" refY="4" orient="auto" markerUnits="strokeWidth">
          {/* Diamond shape for ownership */}
          <path d="M0,0 L4,4 L0,8 L-4,4 z" fill={strokeColor} />
        </marker>
      </defs>
      
      <path d={edgePath} fill="none" stroke={strokeColor} strokeWidth={4} strokeOpacity={0.3} filter={`url(#${filterId})`} />
      
      {/* Solid line for ownership */}
      <BaseEdge
        id={id}
        path={edgePath}
        markerEnd={`url(#${markerId})`}
        style={{
          stroke: strokeColor,
          strokeWidth: 2.5,
        }}
      />
    </>
  );
};

export default memo(OwnershipEdge);
