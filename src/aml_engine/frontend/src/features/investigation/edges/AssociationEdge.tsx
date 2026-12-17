import { BaseEdge, getStraightPath, type EdgeProps } from '@xyflow/react';
import { memo } from 'react';

const AssociationEdge = ({ id, sourceX, sourceY, targetX, targetY, data }: EdgeProps<any>) => {
  // Use straight path for associations to differentiate from fund transfers
  const [edgePath] = getStraightPath({ sourceX, sourceY, targetX, targetY });
  
  const strokeColor = '#D946EF'; // Neon Magenta
  const markerId = `arrow-assoc-${id}`;
  const filterId = `glow-assoc-${id}`;

  return (
    <>
      <defs>
        <filter id={filterId} x="-50%" y="-50%" width="200%" height="200%">
          <feGaussianBlur stdDeviation="2" result="blur" />
          <feMerge>
            <feMergeNode in="blur" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
        <marker id={markerId} markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto" markerUnits="strokeWidth">
          <path d="M0,0 L0,6 L7,3 z" fill={strokeColor} />
        </marker>
      </defs>
      
      <path d={edgePath} fill="none" stroke={strokeColor} strokeWidth={3} strokeOpacity={0.2} filter={`url(#${filterId})`} />
      
      <BaseEdge
        id={id}
        path={edgePath}
        markerEnd={`url(#${markerId})`}
        style={{
          stroke: strokeColor,
          strokeWidth: 1.5,
          strokeDasharray: '2 4', // Tighter dots
          animation: 'dashdraw 2s linear infinite', // Slower animation
        }}
      />
      
      {/* Edge Label */}
      {data?.label && (
        <text>
          <textPath href={`#${id}`} startOffset="50%" textAnchor="middle" fill="#D946EF" fontSize="8" className="font-mono uppercase tracking-widest drop-shadow-[0_0_2px_#D946EF]">
            {data.label}
          </textPath>
        </text>
      )}
    </>
  );
};

export default memo(AssociationEdge);
