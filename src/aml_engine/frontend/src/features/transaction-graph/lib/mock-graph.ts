import type { Node, Edge } from '@xyflow/react';
import type { AmlNodeData, AmlEdgeData, RelationshipRow } from './graph.types';

type N = Node<AmlNodeData & Record<string, unknown>>;
type E = Edge<AmlEdgeData & Record<string, unknown>>;

export const mockNodes: N[] = [
  { id: 'n-center', type: 'entityNode', position: { x: 520, y: 320 }, data: { id: 'n-center', kind: 'entity', label: 'AL RASHID HOLDING LLC', jurisdiction: 'AE', riskScore: 100, riskBand: 'critical', indicators: ['SAN','JUR','PEP','STRUCTURING','SAR','MULE'], isRedacted: false } },
  { id: 'n1', type: 'shellNode', position: { x: 520, y: 60 }, data: { id: 'n1', kind: 'shell', label: 'ORION TRADE DMCC', jurisdiction: 'AE', riskScore: 92, riskBand: 'critical', indicators: ['SAN','STRUCTURING'], uboOpacity: 0.9 } },
  { id: 'n2', type: 'accountNode', position: { x: 820, y: 120 }, data: { id: 'n2', kind: 'account', label: 'ACCT •• 8841', jurisdiction: 'AE', riskScore: 88, riskBand: 'critical', indicators: ['MULE','STRUCTURING'] } },
  { id: 'n3', type: 'pepNode', position: { x: 960, y: 320 }, data: { id: 'n3', kind: 'pep', label: 'K. AL-MANSOUR (PEP)', jurisdiction: 'QA', riskScore: 84, riskBand: 'high', indicators: ['PEP','JUR'] } },
  { id: 'n4', type: 'shellNode', position: { x: 840, y: 540 }, data: { id: 'n4', kind: 'shell', label: 'SILK ROUTE LTD', jurisdiction: 'VG', riskScore: 96, riskBand: 'critical', indicators: ['SAN','JUR','MULE'] } },
  { id: 'n5', type: 'accountNode', position: { x: 520, y: 600 }, data: { id: 'n5', kind: 'account', label: 'ACCT •• 2209', jurisdiction: 'HK', riskScore: 79, riskBand: 'high', indicators: ['STRUCTURING','JUR'] } },
  { id: 'n6', type: 'countryNode', position: { x: 200, y: 540 }, data: { id: 'n6', kind: 'country', label: 'HIGH-RISK CORRIDOR: IR', jurisdiction: 'IR', riskScore: 98, riskBand: 'critical', indicators: ['SAN','JUR'] } },
  { id: 'n7', type: 'entityNode', position: { x: 80, y: 320 }, data: { id: 'n7', kind: 'entity', label: 'NORTHSTAR IMPORTS', jurisdiction: 'TR', riskScore: 71, riskBand: 'high', indicators: ['JUR'] } },
  { id: 'n8', type: 'accountNode', position: { x: 200, y: 120 }, data: { id: 'n8', kind: 'account', label: 'ACCT •• 5502', jurisdiction: 'GB', riskScore: 45, riskBand: 'medium', indicators: [] } },
  { id: 'n9', type: 'shellNode', position: { x: 700, y: 0 }, data: { id: 'n9', kind: 'shell', label: 'CASPIAN FREIGHT LLC', jurisdiction: 'RU', riskScore: 90, riskBand: 'critical', indicators: ['SAN','JUR'] } },
  { id: 'n10', type: 'accountNode', position: { x: 1040, y: 160 }, data: { id: 'n10', kind: 'account', label: 'ACCT •• 9012', jurisdiction: 'SG', riskScore: 62, riskBand: 'medium', indicators: ['MULE'] } },
  { id: 'n11', type: 'entityNode', position: { x: 1040, y: 480 }, data: { id: 'n11', kind: 'entity', label: 'DELTA BROKERS SA', jurisdiction: 'PA', riskScore: 83, riskBand: 'high', indicators: ['STRUCTURING','JUR'] } },
  { id: 'n12', type: 'accountNode', position: { x: 700, y: 680 }, data: { id: 'n12', kind: 'account', label: 'ACCT •• 3340', jurisdiction: 'US', riskScore: 38, riskBand: 'low', indicators: [] } },
  { id: 'n13', type: 'shellNode', position: { x: 340, y: 700 }, data: { id: 'n13', kind: 'shell', label: 'ONYX CAPITAL BVI', jurisdiction: 'VG', riskScore: 91, riskBand: 'critical', indicators: ['SAN','MULE'] } },
  { id: 'n14', type: 'entityNode', position: { x: 0, y: 520 }, data: { id: 'n14', kind: 'entity', label: 'EASTPORT LOGISTICS', jurisdiction: 'CN', riskScore: 67, riskBand: 'medium', indicators: ['JUR'] } },
  { id: 'n15', type: 'accountNode', position: { x: 0, y: 140 }, data: { id: 'n15', kind: 'account', label: 'ACCT •• 1188', jurisdiction: 'DE', riskScore: 28, riskBand: 'low', indicators: [] } },
  { id: 'n16', type: 'pepNode', position: { x: 340, y: -20 }, data: { id: 'n16', kind: 'pep', label: 'R. PETROV (PEP)', jurisdiction: 'RU', riskScore: 87, riskBand: 'high', indicators: ['PEP','SAN'] } },
];

export const mockEdges: E[] = [
  { id: 'e1', source: 'n-center', target: 'n1', type: 'fundFlow', animated: true, data: { id: 'e1', source: 'n-center', target: 'n1', kind: 'fund_flow', amount: 1250000, currency: 'USD', channel: 'swift', suspicious: true, hops: 1, label: '$1.25M SWIFT' } },
  { id: 'e2', source: 'n-center', target: 'n2', type: 'fundFlow', animated: true, data: { id: 'e2', source: 'n-center', target: 'n2', kind: 'fund_flow', amount: 98000, currency: 'USD', channel: 'cash', suspicious: true, hops: 1, label: '$98k Cash' } },
  { id: 'e3', source: 'n-center', target: 'n3', type: 'ownership', data: { id: 'e3', source: 'n-center', target: 'n3', kind: 'ownership', suspicious: false, hops: 1, label: 'UBO 25%' } },
  { id: 'e4', source: 'n-center', target: 'n4', type: 'fundFlow', animated: true, data: { id: 'e4', source: 'n-center', target: 'n4', kind: 'fund_flow', amount: 3400000, currency: 'USD', channel: 'wire', suspicious: true, hops: 1, label: '$3.4M Wire' } },
  { id: 'e5', source: 'n-center', target: 'n5', type: 'fundFlow', animated: true, data: { id: 'e5', source: 'n-center', target: 'n5', kind: 'fund_flow', amount: 220000, currency: 'USD', channel: 'crypto', suspicious: true, hops: 1, label: '$220k Crypto' } },
  { id: 'e6', source: 'n-center', target: 'n6', type: 'fundFlow', animated: true, data: { id: 'e6', source: 'n-center', target: 'n6', kind: 'fund_flow', amount: 5100000, currency: 'USD', channel: 'swift', suspicious: true, hops: 1, label: '$5.1M SWIFT' } },
  { id: 'e7', source: 'n-center', target: 'n7', type: 'ownership', data: { id: 'e7', source: 'n-center', target: 'n7', kind: 'ownership', suspicious: false, hops: 1, label: 'Shareholder' } },
  { id: 'e8', source: 'n-center', target: 'n8', type: 'fundFlow', data: { id: 'e8', source: 'n-center', target: 'n8', kind: 'fund_flow', amount: 45000, currency: 'USD', channel: 'ach', suspicious: false, hops: 1, label: '$45k ACH' } },
  { id: 'e9', source: 'n1', target: 'n9', type: 'fundFlow', animated: true, data: { id: 'e9', source: 'n1', target: 'n9', kind: 'fund_flow', amount: 900000, currency: 'USD', channel: 'wire', suspicious: true, hops: 2, label: '$900k Wire' } },
  { id: 'e10', source: 'n2', target: 'n10', type: 'fundFlow', data: { id: 'e10', source: 'n2', target: 'n10', kind: 'fund_flow', amount: 60000, currency: 'USD', channel: 'internal', suspicious: true, hops: 2, label: '$60k Internal' } },
  { id: 'e11', source: 'n4', target: 'n11', type: 'ownership', data: { id: 'e11', source: 'n4', target: 'n11', kind: 'ownership', suspicious: false, hops: 2, label: 'UBO 60%' } },
  { id: 'e12', source: 'n5', target: 'n12', type: 'fundFlow', data: { id: 'e12', source: 'n5', target: 'n12', kind: 'fund_flow', amount: 30000, currency: 'USD', channel: 'ach', suspicious: false, hops: 2, label: '$30k ACH' } },
  { id: 'e13', source: 'n6', target: 'n13', type: 'fundFlow', animated: true, data: { id: 'e13', source: 'n6', target: 'n13', kind: 'fund_flow', amount: 2100000, currency: 'USD', channel: 'swift', suspicious: true, hops: 2, label: '$2.1M SWIFT' } },
  { id: 'e14', source: 'n7', target: 'n14', type: 'fundFlow', data: { id: 'e14', source: 'n7', target: 'n14', kind: 'fund_flow', amount: 150000, currency: 'USD', channel: 'wire', suspicious: false, hops: 2, label: '$150k Wire' } },
  { id: 'e15', source: 'n8', target: 'n15', type: 'fundFlow', data: { id: 'e15', source: 'n8', target: 'n15', kind: 'fund_flow', amount: 12000, currency: 'EUR', channel: 'ach', suspicious: false, hops: 2, label: '€12k ACH' } },
  { id: 'e16', source: 'n1', target: 'n16', type: 'ownership', data: { id: 'e16', source: 'n1', target: 'n16', kind: 'ownership', suspicious: false, hops: 2, label: 'Director' } },
];

export const mockRelationships: RelationshipRow[] = [
  { id: 'TX-88421', counterparty: 'ORION TRADE DMCC', country: 'AE', score: 92, channel: 'swift', indicators: ['SAN','STRUCTURING'], asOf: '2026-12-12', nodeId: 'n1' },
  { id: 'TX-88422', counterparty: 'ACCT •• 8841', country: 'AE', score: 88, channel: 'cash', indicators: ['MULE','STRUCTURING'], asOf: '2026-12-12', nodeId: 'n2' },
  { id: 'TX-88423', counterparty: 'K. AL-MANSOUR (PEP)', country: 'QA', score: 84, channel: 'ownership', indicators: ['PEP','JUR'], asOf: '2026-12-11', nodeId: 'n3' },
  { id: 'TX-88424', counterparty: 'SILK ROUTE LTD', country: 'VG', score: 96, channel: 'wire', indicators: ['SAN','JUR','MULE'], asOf: '2026-12-11', nodeId: 'n4' },
  { id: 'TX-88425', counterparty: 'ACCT •• 2209', country: 'HK', score: 79, channel: 'crypto', indicators: ['STRUCTURING','JUR'], asOf: '2026-12-10', nodeId: 'n5' },
  { id: 'TX-88426', counterparty: 'HIGH-RISK CORRIDOR: IR', country: 'IR', score: 98, channel: 'swift', indicators: ['SAN','JUR'], asOf: '2026-12-10', nodeId: 'n6' },
  { id: 'TX-88427', counterparty: 'NORTHSTAR IMPORTS', country: 'TR', score: 71, channel: 'ownership', indicators: ['JUR'], asOf: '2026-12-09', nodeId: 'n7' },
  { id: 'TX-88428', counterparty: 'ACCT •• 5502', country: 'GB', score: 45, channel: 'ach', indicators: [], asOf: '2026-12-09', nodeId: 'n8' },
];
