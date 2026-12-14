import { useCallback, useMemo, useState } from 'react';
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  Panel,
  useNodesState,
  useEdgesState,
  type Node,
  type Edge,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { mockNodes, mockEdges } from '../lib/mock-graph';
import type { AmlNodeData, AmlEdgeData } from '../lib/graph.types';
import { EntityNode } from './nodes/EntityNode';
import { AccountNode } from './nodes/AccountNode';
import { ShellCompanyNode } from './nodes/ShellCompanyNode';
import { HighRiskCountryNode, PepNode } from './nodes/HighRiskCountryNode';
import { FundFlowEdge } from './edges/FundFlowEdge';
import { OwnershipEdge } from './edges/OwnershipEdge';
import { useFilteredGraph } from '../hooks/useNetworkRiskPropagation';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Slider } from '@/components/ui/slider';
import { Switch } from '@/components/ui/switch';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { ChevronDown, ChevronUp, Search, ZoomIn } from 'lucide-react';

const nodeTypes = { entityNode: EntityNode, accountNode: AccountNode, shellNode: ShellCompanyNode, countryNode: HighRiskCountryNode, pepNode: PepNode };
const edgeTypes = { fundFlow: FundFlowEdge, ownership: OwnershipEdge };

export interface GraphFilters {
  minRisk: number;
  maxHops: number;
  showOwnership: boolean;
  alwaysShowNetworkRisk: boolean;
  query: string;
}

interface Props {
  onSelectNode?: (id: string | null) => void;
  selectedNodeId?: string | null;
}

export function TransactionFlow({ onSelectNode, selectedNodeId }: Props) {
  const [filters, setFilters] = useState<GraphFilters>({ minRisk: 0, maxHops: 3, showOwnership: true, alwaysShowNetworkRisk: true, query: '' });
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [nodesState, , onNodesChange] = useNodesState<Node<AmlNodeData>>(mockNodes as Node<AmlNodeData>[]);
  const [edgesState, , onEdgesChange] = useEdgesState<Edge<AmlEdgeData>>(mockEdges as Edge<AmlEdgeData>[]);

  const { nodes: filteredNodes, edges: filteredEdges } = useFilteredGraph(nodesState, edgesState, { ...filters, showHistorical: true });

  const nodes = useMemo(() => filteredNodes.map(n => ({ ...n, selected: n.id === selectedNodeId })), [filteredNodes, selectedNodeId]);
  const edges = useMemo(() => filteredEdges.map(e => ({ ...e })), [filteredEdges]);

  const onNodeClick = useCallback((_: unknown, node: Node) => onSelectNode?.(node.id), [onSelectNode]);

  return (
    <div className="h-full w-full relative">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onNodeClick={onNodeClick}
        onPaneClick={() => onSelectNode?.(null)}
        nodeTypes={nodeTypes as any}
        edgeTypes={edgeTypes as any}
        fitView
        minZoom={0.2}
        maxZoom={1.8}
        defaultEdgeOptions={{ type: 'fundFlow' }}
        proOptions={{ hideAttribution: true }}
        className="bg-[#0a0f1c]"
      >
        <Background gap={28} size={1} color="#132033" />
        <MiniMap
          nodeColor={(n) => {
            const d = n.data as unknown as AmlNodeData;
            if (d.riskScore >= 85) return '#ef4444';
            if (d.riskScore >= 70) return '#f59e0b';
            return '#22d3ee';
          }}
          maskColor="rgba(10,15,28,0.75)"
          className="!bg-[#0f1626] !border-slate-700 hidden sm:block"
        />
        <Controls className="!bg-[#111b2d] !border-slate-700 [&_button]:!bg-transparent [&_button]:!border-slate-700 [&_button]:!fill-slate-200" />
        <Panel position="top-left" className="m-2 max-w-[calc(100%-1rem)]">
          <Card className="w-[min(18rem,calc(100vw-2rem))] sm:w-72 bg-[#0f1728]/92 border-slate-700/70 backdrop-blur text-slate-100 shadow-xl">
            <div className="p-3 space-y-3">
              <button type="button" className="flex items-center justify-between gap-2 w-full text-left" onClick={() => setFiltersOpen((v) => !v)}>
                <div className="flex items-center gap-2">
                  <div className="text-xs font-semibold tracking-wide text-cyan-300">GRAPH FILTERS</div>
                  <Badge variant="outline" className="text-[10px] border-cyan-500/40 text-cyan-200">LIVE</Badge>
                </div>
                <span className="text-slate-400 sm:hidden">{filtersOpen ? <ChevronUp size={14} /> : <ChevronDown size={14} />}</span>
              </button>
              <div className={`${filtersOpen ? 'block' : 'hidden'} sm:block space-y-3`}>
                <div className="relative">
                  <Search size={13} className="absolute left-2 top-2.5 text-slate-400" />
                  <Input value={filters.query} onChange={(e) => setFilters(f => ({ ...f, query: e.target.value }))} placeholder="Search entity / corridor..." className="h-8 pl-7 bg-[#0a1220] border-slate-700 text-xs" />
                </div>
                <div>
                  <div className="flex justify-between text-[10px] text-slate-400 mb-1"><span>Minimum Risk Score</span><span className="text-cyan-300 font-mono">{filters.minRisk}</span></div>
                  <Slider value={filters.minRisk} min={0} max={100} step={5} onValueChange={(v) => setFilters(f => ({ ...f, minRisk: v }))} />
                </div>
                <div>
                  <div className="flex justify-between text-[10px] text-slate-400 mb-1"><span>Hops Distance</span><span className="text-cyan-300 font-mono">{filters.maxHops}</span></div>
                  <Slider value={filters.maxHops} min={1} max={3} step={1} onValueChange={(v) => setFilters(f => ({ ...f, maxHops: v }))} />
                </div>
                <div className="flex items-center justify-between text-[11px] gap-3">
                  <span className="text-slate-300">Show Ownership Links</span>
                  <Switch checked={filters.showOwnership} onCheckedChange={(v) => setFilters(f => ({ ...f, showOwnership: v }))} />
                </div>
                <div className="flex items-center justify-between text-[11px] gap-3">
                  <span className="text-slate-300">Always Show Network Risk</span>
                  <Switch checked={filters.alwaysShowNetworkRisk} onCheckedChange={(v) => setFilters(f => ({ ...f, alwaysShowNetworkRisk: v }))} />
                </div>
                <div className="pt-1 flex gap-2 items-center">
                  <Button size="sm" variant="outline" className="h-7 text-[10px] border-slate-600 bg-transparent text-slate-200 hover:bg-slate-800" onClick={() => setFilters({ minRisk: 0, maxHops: 3, showOwnership: true, alwaysShowNetworkRisk: true, query: '' })}>Reset</Button>
                  <div className="ml-auto flex items-center gap-1 text-[10px] text-slate-400"><ZoomIn size={12}/>Scroll to zoom</div>
                </div>
              </div>
            </div>
          </Card>
        </Panel>
        <Panel position="top-right" className="m-2 hidden md:block">
          <div className="bg-[#0f1728]/92 border border-slate-700/70 rounded-lg px-3 py-2 text-[10px] text-slate-300 backdrop-blur space-y-1">
            <div className="font-semibold text-slate-200 mb-1">LEGEND</div>
            <div className="flex items-center gap-2"><span className="w-3 h-0.5 bg-red-500 inline-block"></span>Suspicious fund flow</div>
            <div className="flex items-center gap-2"><span className="w-3 h-0.5 bg-slate-500 inline-block"></span>Ownership / UBO</div>
            <div className="flex items-center gap-2"><span className="w-2 h-2 rounded-full bg-red-400 inline-block"></span>High risk / SAN</div>
            <div className="flex items-center gap-2"><span className="w-2 h-2 rounded-full bg-yellow-400 inline-block"></span>PEP</div>
          </div>
        </Panel>
        <Panel position="bottom-left" className="m-2 md:hidden">
          <div className="bg-[#0f1728]/92 border border-slate-700/70 rounded-lg px-3 py-2 text-[10px] text-slate-300 backdrop-blur flex flex-wrap gap-x-3 gap-y-1 max-w-[calc(100vw-5rem)]">
            <span className="flex items-center gap-1.5"><span className="w-2.5 h-0.5 bg-red-500 inline-block"></span>Suspicious flow</span>
            <span className="flex items-center gap-1.5"><span className="w-2.5 h-0.5 bg-slate-500 inline-block"></span>Ownership</span>
            <span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-yellow-400 inline-block"></span>PEP</span>
          </div>
        </Panel>
      </ReactFlow>
    </div>
  );
}
