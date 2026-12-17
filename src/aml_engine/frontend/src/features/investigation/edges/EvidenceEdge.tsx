import { BaseEdge, getStraightPath, type EdgeProps } from '@xyflow/react';
import { memo } from 'react';

const EvidenceEdge = ({ id, sourceX, sourceY, targetX, targetY, data }: EdgeProps<any>) => {
  const [edgePath] = getStraightPath({ sourceX, sourceY, targetX, targetY });
  
  const strokeColor = '#F59E0B'; // Amber
  const markerId = `arrow-evidence-${id}`;

  return (
    <>
      <defs>
        <marker id={markerId} markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto" markerUnits="strokeWidth">
          <path d="M0,0 L0,6 L7,3 z" fill={strokeColor} />
        </marker>
      </defs>
      
      {/* Simple thin line without heavy glow to keep the graph readable */}
      <BaseEdge
        id={id}
        path={edgePath}
        markerEnd={`url(#${markerId})`}
        style={{
          stroke: strokeColor,
          strokeWidth: 1,
          strokeDasharray: '1 3',
          opacity: 0.8,
        }}
      />
      
      {data?.label && (
        <text>
          <textPath href={`#${id}`} startOffset="50%" textAnchor="middle" fill="#F59E0B" fontSize="7" className="font-mono">
            {data.label}
          </textPath>
        </text>
      )}
    </>
  );
};

export default memo(EvidenceEdge);
