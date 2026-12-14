import { useCallback } from 'react'
import { ReactFlow, Background, Controls, MiniMap, BackgroundVariant } from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import { nodeTypes } from '../nodes'
import { edgeTypes } from '../edges'
import { useGraphStore } from '../../../stores/graphStore'
import { canvasBridge } from './dndBridge'

export function InvestigationCanvas() {
  const nodes = useGraphStore((s) => s.nodes)
  const edges = useGraphStore((s) => s.edges)
  const onNodesChange = useGraphStore((s) => s.onNodesChange)
  const onEdgesChange = useGraphStore((s) => s.onEdgesChange)
  const selectNode = useGraphStore((s) => s.selectNode)
  const selectedNodeId = useGraphStore((s) => s.selectedNodeId)

  const onInit = useCallback((instance: any) => {
    canvasBridge.instance = instance
  }, [])

  return (
    <div className="w-full h-full bg-[#050A15]">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onNodeClick={(_, node) => selectNode(node.id)}
        onPaneClick={() => selectNode(null)}
        onInit={onInit}
        nodeTypes={nodeTypes as any}
        edgeTypes={edgeTypes as any}
        fitView
        proOptions={{ hideAttribution: true }}
      >
        <Background variant={BackgroundVariant.Dots} gap={30} size={1} color="#0F2A4A" />
        <Controls className="!bg-[#0A1428]/80 !backdrop-blur-md !border-cyan-800/50 [&_button]:!bg-transparent [&_button]:!border-cyan-800/50 [&_button]:!text-cyan-400 [&_button:hover]:!bg-cyan-900/50 [&_button]:!fill-cyan-400" />
        <MiniMap
          nodeColor={(n: any) => (n.data?.isHighRisk ? '#EF4444' : '#00E5FF')}
          maskColor="rgba(5, 10, 21, 0.8)"
          className="!bg-[#0A1428]/80 !backdrop-blur-md !border !border-cyan-800/50"
        />
      </ReactFlow>
      {selectedNodeId && <div className="absolute bottom-2 left-2 text-xs text-cyan-300">Selected: {selectedNodeId}</div>}
    </div>
  )
}