import { type Node, type Edge } from '@xyflow/react';

export interface DragPayload {
  kind: 'customer' | 'account' | 'transaction' | 'alert';
  entityId: string;
  label: string;
  raw?: any;
}

export function nodeFromPayload(payload: DragPayload, position: { x: number, y: number }): Node {
  return {
    id: `${payload.kind}:${payload.entityId}:${Date.now()}`,
    type: 'entity',
    position,
    data: {
      label: payload.label,
      kind: payload.kind,
      entityId: payload.entityId,
      riskScore: payload.kind === 'alert' ? 85 : 45,
      isHighRisk: payload.kind === 'alert',
    },
  };
}

export function makeTransferEdge(source: string, target: string, data: any): Edge {
  return {
    id: `edge-${source}-${target}-${Date.now()}`,
    source,
    target,
    type: 'transfer',
    data,
    animated: true,
  };
}
