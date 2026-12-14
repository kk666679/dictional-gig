import { type Node, type Edge } from '@xyflow/react';
import type { TransactionItem } from '../../../types/graph';

export function nodesFromFlowGraph(data: any): { nodes: Node[], edges: Edge[] } {
  // Basic transformer for backend generic response
  const nodes = (data.nodes || []).map((n: any) => ({
    id: n.id,
    type: 'entity',
    position: n.position || { x: Math.random() * 500, y: Math.random() * 500 },
    data: {
      ...n.data,
      kind: n.data?.kind || 'customer',
      riskScore: n.data?.riskScore || Math.floor(Math.random() * 100),
      isHighRisk: (n.data?.riskScore || 0) >= 80,
    }
  }));

  const edges = (data.edges || []).map((e: any) => ({
    id: e.id,
    source: e.source,
    target: e.target,
    type: 'transfer',
    data: e.data,
    animated: true,
  }));

  return { nodes, edges };
}

export function nodeFromAlert(alert: any): Node {
  return {
    id: `alert:${alert.id}`,
    type: 'entity',
    position: { x: Math.random() * 400 + 200, y: Math.random() * 400 + 200 },
    data: {
      label: `Alert #${alert.id}`,
      kind: 'alert',
      riskScore: 90,
      isHighRisk: true,
    },
  };
}

export function nodeFromTransaction(txn: TransactionItem): Node {
  return {
    id: `txn:${txn.transaction_id}`,
    type: 'entity',
    position: { x: Math.random() * 400 + 200, y: Math.random() * 400 + 200 },
    data: {
      label: `TXN ${txn.transaction_id}`,
      kind: 'transaction',
      riskScore: 60,
      isHighRisk: false,
    },
  };
}
