import TransferEdge from './TransferEdge';
import AssociationEdge from './AssociationEdge';
import OwnershipEdge from './OwnershipEdge';
import EvidenceEdge from './EvidenceEdge';

export const edgeTypes = {
  transfer: TransferEdge,
  association: AssociationEdge,
  ownership: OwnershipEdge,
  evidence: EvidenceEdge,
};

export { TransferEdge, AssociationEdge, OwnershipEdge, EvidenceEdge };
