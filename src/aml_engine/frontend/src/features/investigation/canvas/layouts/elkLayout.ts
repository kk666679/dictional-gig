import { type Node, type Edge } from '@xyflow/react';
import ELK from 'elkjs/lib/elk.bundled.js';

const elk = new ELK();

/**
 * Deterministic ELK layout. Positions are a pure function of the node/edge
 * ids — the same graph always yields the same layout. Dangling edges are
 * dropped (ELK rejects unknown endpoints); on failure the caller's existing
 * positions (deterministic grid from flowGraphAdapter) are kept unchanged.
 */
export async function layoutWithElk<T extends Node>(nodes: T[], edges: Edge[]): Promise<T[]> {
  if (nodes.length === 0) return nodes;

  const nodeIds = new Set(nodes.map((n) => n.id));
  const validEdges = edges.filter((e) => nodeIds.has(e.source) && nodeIds.has(e.target));

  const graph = {
    id: 'root',
    layoutOptions: {
      'elk.algorithm': 'layered',
      'elk.direction': 'RIGHT',
      'elk.spacing.nodeNode': '80',
      'elk.layered.spacing.nodeNodeBetweenLayers': '100',
    },
    children: nodes.map((n) => ({
      id: n.id,
      width: 60,
      height: 60,
    })),
    edges: validEdges.map((e) => ({
      id: e.id,
      sources: [e.source],
      targets: [e.target],
    })),
  };

  try {
    const layouted = await elk.layout(graph);
    const byId = new Map((layouted.children ?? []).map((c) => [c.id, c]));

    return nodes.map((n) => {
      const elkNode = byId.get(n.id);
      if (elkNode && elkNode.x !== undefined && elkNode.y !== undefined) {
        return { ...n, position: { x: elkNode.x, y: elkNode.y } };
      }
      return n;
    });
  } catch (error) {
    console.error('ELK Layout failed:', error);
    return nodes;
  }
}
