import { useMemo } from 'react';
import type { Node, Edge } from '@xyflow/react';
import type { AmlNodeData, AmlEdgeData } from '../lib/graph.types';

interface Options {
  minRisk: number;
  maxHops: number;
  showOwnership: boolean;
  showHistorical: boolean;
  alwaysShowNetworkRisk: boolean;
  query: string;
}

type AmlNode = Node<AmlNodeData>;
type AmlEdge = Edge<AmlEdgeData>;

export function useFilteredGraph(nodes: AmlNode[], edges: AmlEdge[], opts: Options) {
  return useMemo(() => {
    const q = opts.query.trim().toLowerCase();
    const hop = new Map<string, number>();
    hop.set('n-center', 0);
    const frontier = ['n-center'];
    for (let i = 0; i < frontier.length; i++) {
      const cur = frontier[i]!;
      const d = hop.get(cur) ?? 0;
      for (const e of edges) {
        if (e.source === cur && !hop.has(e.target)) { hop.set(e.target, d + 1); frontier.push(e.target); }
        if (e.target === cur && !hop.has(e.source)) { hop.set(e.source, d + 1); frontier.push(e.source); }
      }
    }

    const visibleNodeIds = new Set<string>();
    for (const n of nodes) {
      const d = hop.get(n.id) ?? 99;
      const withinHops = d <= opts.maxHops;
      const meetsRisk = (n.data.riskScore ?? 0) >= opts.minRisk || n.id === 'n-center';
      const matchesQuery = !q || n.data.label.toLowerCase().includes(q) || (n.data.jurisdiction || '').toLowerCase().includes(q);
      if (withinHops && meetsRisk && matchesQuery) visibleNodeIds.add(n.id);
    }
    visibleNodeIds.add('n-center');

    const filteredEdges = edges.filter((e) => {
      if (!visibleNodeIds.has(e.source) || !visibleNodeIds.has(e.target)) return false;
      if (!opts.showOwnership && e.data?.kind === 'ownership') return false;
      return true;
    });

    const filteredNodes = nodes.map((n) => {
      const d = hop.get(n.id) ?? 99;
      const visible = visibleNodeIds.has(n.id);
      const dimmed = !visible;
      const baseOpacity = visible ? 1 : 0.12;
      return {
        ...n,
        style: { ...(n.style || {}), opacity: baseOpacity, transition: 'opacity 200ms ease' },
        data: { ...n.data, __dimmed: dimmed, __hops: d },
      } as AmlNode;
    });

    return { nodes: filteredNodes, edges: filteredEdges, hop };
  }, [nodes, edges, opts.minRisk, opts.maxHops, opts.showOwnership, opts.showHistorical, opts.alwaysShowNetworkRisk, opts.query]);
}
