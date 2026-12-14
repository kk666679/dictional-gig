import { type Node, type Edge } from '@xyflow/react';
import ELK from 'elkjs/lib/elk.bundled.js';

const elk = new ELK();

export async function layoutWithElk(nodes: Node[], edges: Edge[]): Promise<Node[]> {
  if (nodes.length === 0) return nodes;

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
    edges: edges.map((e) => ({
      id: e.id,
      sources: [e.source],
      targets: [e.target],
    })),
  };

  try {
    const layouted = await elk.layout(graph);
    
    // Map back to React Flow nodes
    return nodes.map((n) => {
      const elkNode = layouted.children?.find((c) => c.id === n.id);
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
