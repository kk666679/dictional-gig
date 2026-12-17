import { describe, it } from 'node:test'
import assert from 'node:assert/strict'

import {
  displayBandFromScore,
  flowGraphToXyflow,
  gridPosition,
  nodeFromAlert,
  nodeFromTransaction,
} from '../src/features/investigation/canvas/flowGraphAdapter.ts'
import type { AlertItem, TransactionItem } from '../src/types/aml.ts'
import { containsForbiddenComplianceTerm, safeDisplayLabel } from '../src/lib/terminology.ts'

const sample = () => ({
  nodes: [
    { id: 'acc-1', label: 'ACCT 1', type: 'account', suspected: false, risk: 82 },
    { id: 'comp-1', label: 'Shell Co', type: 'company', suspected: true, risk: 40 },
    { id: 'acc-2', label: 'ACCT 2', type: 'account', suspected: false, risk: Number.NaN },
    { id: 'acc-1', label: 'DUPE', type: 'account', suspected: false, risk: 1 },
    { id: '', label: 'No id', type: 'account', suspected: false, risk: 10 },
  ],
  edges: [
    { source: 'acc-1', target: 'comp-1', amount: 1250.5, count: 3 },
    { source: 'acc-1', target: 'ghost', amount: 1, count: 1 },
    { source: 'ghost', target: 'acc-2', amount: 2, count: 1 },
  ],
})

describe('flowGraphToXyflow', () => {
  it('handles null/undefined/empty payloads', () => {
    assert.deepEqual(flowGraphToXyflow(null), { nodes: [], edges: [] })
    assert.deepEqual(flowGraphToXyflow(undefined), { nodes: [], edges: [] })
    assert.deepEqual(flowGraphToXyflow({ nodes: [], edges: [] }), { nodes: [], edges: [] })
  })

  it('dedupes nodes and skips invalid ids', () => {
    const { nodes } = flowGraphToXyflow(sample() as never)
    assert.equal(nodes.length, 3)
    assert.equal(nodes[0].data.label, 'ACCT 1')
  })

  it('maps backend types verbatim (company/account only)', () => {
    const { nodes } = flowGraphToXyflow(sample() as never)
    assert.equal(nodes[0].type, 'account')
    assert.equal(nodes[0].data.kind, 'account')
    assert.equal(nodes[1].type, 'company')
    assert.equal(nodes[1].data.kind, 'company')
  })

  it('preserves backend risk/suspected; missing risk stays UNASSESSED', () => {
    const { nodes } = flowGraphToXyflow(sample() as never)
    assert.equal(nodes[0].data.riskScore, 82)
    assert.equal(nodes[0].data.riskBand, 'HIGH')
    assert.equal(nodes[0].data.isHighRisk, true)
    assert.equal(nodes[1].data.suspected, true)
    assert.equal(nodes[1].data.isHighRisk, false)
    assert.equal(nodes[2].data.riskScore, undefined)
    assert.equal(nodes[2].data.riskBand, 'UNASSESSED')
    assert.equal(nodes[2].data.isHighRisk, false)
  })

  it('never invents jurisdiction or ownership', () => {
    const { nodes, edges } = flowGraphToXyflow(sample() as never)
    for (const n of nodes) assert.equal(n.data.jurisdiction, undefined)
    for (const e of edges) assert.equal(e.data.kind, 'transfer')
  })

  it('drops dangling edges and preserves amount/count with deterministic ids', () => {
    const { edges } = flowGraphToXyflow(sample() as never)
    assert.equal(edges.length, 1)
    assert.equal(edges[0].id, 'acc-1->comp-1')
    assert.equal(edges[0].type, 'transfer')
    assert.equal(edges[0].data.amount, 1250.5)
    assert.equal(edges[0].data.count, 3)
  })

  it('is deterministic: identical input yields identical output (incl. positions)', () => {
    const a = flowGraphToXyflow(sample() as never)
    const b = flowGraphToXyflow(sample() as never)
    assert.deepEqual(a, b)
  })
})

describe('displayBandFromScore', () => {
  it('maps backend scores to presentation bands', () => {
    assert.equal(displayBandFromScore(75), 'HIGH')
    assert.equal(displayBandFromScore(50), 'MEDIUM')
    assert.equal(displayBandFromScore(1), 'LOW')
    assert.equal(displayBandFromScore(0), 'MINIMAL')
    assert.equal(displayBandFromScore(undefined), 'UNASSESSED')
    assert.equal(displayBandFromScore(null), 'UNASSESSED')
    assert.equal(displayBandFromScore(Number.NaN), 'UNASSESSED')
  })
})

describe('gridPosition', () => {
  it('is a pure function of index', () => {
    assert.deepEqual(gridPosition(0, 9), { x: 0, y: 0 })
    assert.deepEqual(gridPosition(4, 9), { x: 260, y: 170 })
    assert.deepEqual(gridPosition(4, 9), gridPosition(4, 9))
  })
})

describe('nodeFromTransaction / nodeFromAlert', () => {
  const txn: TransactionItem = {
    transaction_id: 'TX-1',
    source_account: 'acc-a',
    destination_account: 'acc-b',
    amount: 42,
    currency: 'USD',
    transaction_time: '2026-12-15T00:00:00Z',
    payment_channel: 'wire',
    transaction_reference: null,
    merchant_id: null,
    transaction_purpose: null,
  }

  it('transaction node carries real amount/accounts and no invented risk', () => {
    const p = { x: 111, y: 222 }
    const n = nodeFromTransaction(txn, p)
    assert.equal(n.id, 'txn:TX-1')
    assert.equal(n.type, 'transaction')
    assert.deepEqual(n.position, p)
    assert.equal(n.data.amount, 42)
    assert.equal(n.data.sourceAccount, 'acc-a')
    assert.equal(n.data.destinationAccount, 'acc-b')
    assert.equal(n.data.riskScore, undefined)
    assert.equal(n.data.riskBand, 'UNASSESSED')
  })

  const alert: AlertItem = {
    id: 7,
    rule_id: 'STRUCTURING_01',
    transaction_id: 'TX-1',
    entity_id: 'acc-a',
    triage_status: 'NEW',
    evidence: {},
  }

  it('alert node carries rule/status and no invented risk', () => {
    const p = { x: 5, y: 6 }
    const n = nodeFromAlert(alert, p)
    assert.equal(n.id, 'alert:7')
    assert.equal(n.type, 'alert')
    assert.deepEqual(n.position, p)
    assert.equal(n.data.ruleId, 'STRUCTURING_01')
    assert.equal(n.data.status, 'NEW')
    assert.equal(n.data.subtitle, 'acc-a')
    assert.equal(n.data.riskScore, undefined)
    assert.equal(n.data.riskBand, 'UNASSESSED')
  })
})

describe('compliance terminology', () => {
  it('detects forbidden terms case-insensitively with word boundaries', () => {
    assert.equal(containsForbiddenComplianceTerm('GUILTY finding'), true)
    assert.equal(containsForbiddenComplianceTerm('criminality is not determined'), false)
    assert.equal(containsForbiddenComplianceTerm('mule-like'), true)
  })
  it('keeps neutral labels safe and maps internal compliance stages', () => {
    assert.equal(safeDisplayLabel('confirmed_illicit'), 'Corroborated adverse finding')
    assert.equal(safeDisplayLabel('under_review'), 'Under review')
  })
})
