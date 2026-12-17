import type { Edge, Node } from '@xyflow/react'
import type { GraphEdgeData, GraphNodeData } from '../../../types/graph'
import { HIGH_RISK_SCORE, displayBandFromScore } from './flowGraphAdapter'

export interface DragPayload {
  kind: 'customer' | 'account' | 'transaction' | 'alert'
  entityId: string
  label: string
  /** Only set from a real backend risk value; absent => UNASSESSED. */
  riskScore?: number
  suspected?: boolean
  raw?: unknown
}

let instanceCounter = 0

export function nodeFromPayload(
  payload: DragPayload,
  position: { x: number; y: number },
): Node<GraphNodeData> {
  instanceCounter += 1
  const risk = typeof payload.riskScore === 'number' && Number.isFinite(payload.riskScore) ? payload.riskScore : undefined
  return {
    id: `${payload.kind}:${payload.entityId}:${instanceCounter}`,
    type: payload.kind === 'account' ? 'account' : payload.kind === 'transaction' ? 'transaction' : payload.kind === 'alert' ? 'alert' : 'entity',
    position,
    data: {
      label: payload.label,
      kind: payload.kind,
      entityId: payload.entityId,
      riskScore: risk,
      riskBand: displayBandFromScore(risk),
      suspected: payload.suspected,
      isHighRisk: risk !== undefined && risk >= HIGH_RISK_SCORE,
    },
  }
}

export function makeTransferEdge(source: string, target: string, data: GraphEdgeData): Edge<GraphEdgeData> {
  instanceCounter += 1
  return {
    id: `edge-${source}-${target}-${instanceCounter}`,
    source,
    target,
    type: 'transfer',
    data,
    animated: true,
  }
}
