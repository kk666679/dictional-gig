export type RiskBand = 'low' | 'medium' | 'high' | 'critical';
export type IndicatorCode = 'SAN' | 'JUR' | 'PEP' | 'STRUCTURING' | 'SAR' | 'MULE';
export type NodeKind = 'entity' | 'account' | 'shell' | 'country' | 'pep';
export type Channel = 'wire' | 'ach' | 'swift' | 'cash' | 'internal' | 'crypto';

export interface AmlNodeData extends Record<string, unknown> {
  id: string;
  kind: NodeKind;
  label: string;
  jurisdiction?: string;
  riskScore: number;
  riskBand: RiskBand;
  indicators: IndicatorCode[];
  uboOpacity?: number;
  isRedacted?: boolean;
}

export interface AmlEdgeData extends Record<string, unknown> {
  id: string;
  source: string;
  target: string;
  kind: 'fund_flow' | 'ownership';
  amount?: number;
  currency?: string;
  channel?: Channel;
  timestamp?: string;
  suspicious?: boolean;
  hops?: number;
  label?: string;
}

export interface RelationshipRow {
  id: string;
  counterparty: string;
  country: string;
  score: number;
  channel: Channel | 'ownership';
  indicators: IndicatorCode[];
  asOf: string;
  nodeId: string;
}
