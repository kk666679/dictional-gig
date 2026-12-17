import type { Edge, Node } from '@xyflow/react'
import type { AlertItem, FlowGraphResponse, TransactionItem } from '../../../types/aml'
import type { GraphEdgeData, GraphNodeData, GraphRiskBand } from '../../../types/graph'

export type AmlCanvasNode = Node<GraphNodeData>
export type AmlCanvasEdge = Edge<GraphEdgeData>

/**
 * Canonical flow-graph adapter — the single pipeline from backend payload
 * (`GET /api/dashboard/flow-graph`) to React Flow nodes/edges.
 *
 * Provenance rule: every displayed property must trace to a backend signal.
 * Nothing here invents risk scores, positions, jurisdictions, PEP status, or
 * ownership relationships.
 *
 * | Property        | Permitted source                                  |
 * | --------------- | ------------------------------------------------- |
 * | Risk score      | backend node `risk` field (absent => UNASSESSED)  |
 * | Shell styling   | backend node `suspected` flag                     |
 * | Transfer amount | backend edge `amount`                           |
 * | Transfer count  | backend edge `count`                              |
 * | Country / PEP   | intelligence data only, if explicitly present     |
 * | Ownership       | actual ownership endpoint only (none today)       |
 * | Node position   | deterministic grid here; ELK layout in the page   |
 */

/** Presentation threshold only: score at/above which a node is styled high-risk. */
export const HIGH_RISK_SCORE = 75

/** Presentation band derived solely from the backend numeric score. */
export function displayBandFromScore(score: number | undefined | null): GraphRiskBand {
  if (score === undefined || score === null || !Number.isFinite(score)) return 'UNASSESSED'
  if (score >= HIGH_RISK_SCORE) return 'HIGH'
  if (score >= 50) return 'MEDIUM'
  if (score > 0) return 'LOW'
  return 'MINIMAL'
}

/** Deterministic grid position by index — never random. */
export function gridPosition(index: number, total: number): { x: number; y: number } {
  const cols = Math.max(1, Math.ceil(Math.sqrt(Math.max(total, 1))))
  const col = index % cols
  const row = Math.floor(index / cols)
  return { x: col * 260, y: row * 170 }
}

export function flowGraphToXyflow(data: FlowGraphResponse | null | undefined): { nodes: AmlCanvasNode[]; edges: AmlCanvasEdge[] } {
  const rawNodes = data?.nodes ?? []
  const rawEdges = data?.edges ?? []

  const nodes: AmlCanvasNode[] = []
  const seen = new Set<string>()
  for (const n of rawNodes) {
    if (!n || typeof n.id !== 'string' || n.id.length === 0) continue
    if (seen.has(n.id)) continue
    seen.add(n.id)
    const kind = n.type === 'company' ? 'company' : 'account'
    const risk = typeof n.risk === 'number' && Number.isFinite(n.risk) ? n.risk : undefined
    nodes.push({
      id: n.id,
      type: kind,
      position: gridPosition(nodes.length, rawNodes.length),
      data: {
        label: n.label ?? n.id,
        kind,
        entityId: n.id,
        riskScore: risk,
        riskBand: displayBandFromScore(risk),
        suspected: Boolean(n.suspected),
        isHighRisk: risk !== undefined && risk >= HIGH_RISK_SCORE,
      },
    })
  }

  const edges: AmlCanvasEdge[] = []
  for (const e of rawEdges) {
    if (!e || !seen.has(e.source) || !seen.has(e.target)) continue
    edges.push({
      id: `${e.source}->${e.target}`,
      source: e.source,
      target: e.target,
      type: 'transfer',
      animated: true,
      data: {
        kind: 'transfer',
        amount: typeof e.amount === 'number' && Number.isFinite(e.amount) ? e.amount : undefined,
        count: typeof e.count === 'number' && Number.isFinite(e.count) ? e.count : undefined,
      },
    })
  }

  return { nodes, edges }
}

/** Transaction node: carries real amount/accounts; risk is unknown (UNASSESSED), never invented. */
export function nodeFromTransaction(
  txn: TransactionItem,
  position: { x: number; y: number },
): AmlCanvasNode {
  return {
    id: `txn:${txn.transaction_id}`,
    type: 'transaction',
    position,
    data: {
      label: txn.transaction_id,
      kind: 'transaction',
      entityId: txn.transaction_id,
      riskBand: 'UNASSESSED',
      amount: txn.amount,
      currency: txn.currency,
      sourceAccount: txn.source_account,
      destinationAccount: txn.destination_account,
      subtitle: `${txn.source_account} → ${txn.destination_account}`,
    },
  }
}

/** Alert node: rule/status from the backend finding; no invented risk score. */
export function nodeFromAlert(alert: AlertItem, position: { x: number; y: number }): AmlCanvasNode {
  return {
    id: `alert:${alert.id}`,
    type: 'alert',
    position,
    data: {
      label: alert.rule_id,
      kind: 'alert',
      entityId: String(alert.id),
      ruleId: alert.rule_id,
      status: alert.triage_status,
      riskBand: 'UNASSESSED',
      subtitle: alert.entity_id ?? alert.transaction_id ?? undefined,
    },
  }
}
