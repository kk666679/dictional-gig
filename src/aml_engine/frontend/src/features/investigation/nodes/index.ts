import EntityNode from './EntityNode'
import AccountNode from './AccountNode'
import AlertNode from './AlertNode'
import TransactionNode from './TransactionNode'

export const nodeTypes = {
  entity: EntityNode,
  account: AccountNode,
  alert: AlertNode,
  transaction: TransactionNode,
  customer: EntityNode,
  company: EntityNode,
}

export { EntityNode, AccountNode, AlertNode, TransactionNode }