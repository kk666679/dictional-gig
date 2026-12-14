export type EvidenceKind = 'document' | 'transaction' | 'web' | 'media' | 'note';

export interface BaseEvidence {
  id: string;
  kind: EvidenceKind;
  name: string;
  timestamp: string;
  addedBy: string;
}

export interface DocumentEvidence extends BaseEvidence {
  kind: 'document';
  fileType: 'PDF' | 'DOCX' | 'XLSX';
  fileSize: string;
  extractedText?: string;
}

export interface TransactionEvidence extends BaseEvidence {
  kind: 'transaction';
  transactionId: string;
  amount: number;
  currency: string;
  riskScore: number;
}

export interface WebEvidence extends BaseEvidence {
  kind: 'web';
  url: string;
  source: string; // e.g., "Adverse Media", "Twitter", "Registry"
}

export interface MediaEvidence extends BaseEvidence {
  kind: 'media';
  mediaType: 'image' | 'video' | 'audio';
  thumbnailUrl?: string;
}

export interface NoteEvidence extends BaseEvidence {
  kind: 'note';
  content: string;
  tags: string[];
}

export type Evidence = DocumentEvidence | TransactionEvidence | WebEvidence | MediaEvidence | NoteEvidence;
