import { create } from 'zustand'
import { addEdge, type Connection, type Edge, type Node, type OnNodesChange, type OnEdgesChange } from '@xyflow/react'
import { applyNodeChanges, applyEdgeChanges } from '@xyflow/system'
import type { GraphEdgeData, GraphNodeData } from '../types/graph'

export type AmlNode = Node<GraphNodeData>
export type AmlEdge = Edge<GraphEdgeData>

interface GraphState {
  nodes: AmlNode[]
  edges: AmlEdge[]
  selectedNodeId: string | null
  setNodes: (nodes: AmlNode[]) => void
  setEdges: (edges: AmlEdge[]) => void
  setGraph: (nodes: AmlNode[], edges: AmlEdge[]) => void
  addNode: (node: AmlNode) => void
  upsertNodes: (nodes: AmlNode[]) => void
  upsertEdges: (edges: AmlEdge[]) => void
  selectNode: (id: string | null) => void
  setSelectedNodeId: (id: string | null) => void
  onNodesChange: OnNodesChange<AmlNode>
  onEdgesChange: OnEdgesChange<AmlEdge>
  onConnect: (connection: Connection) => void
  resetGraph: () => void
}

export const useGraphStore = create<GraphState>((set) => ({
  nodes: [],
  edges: [],
  selectedNodeId: null,
  setNodes: (nodes) => set({ nodes }),
  setEdges: (edges) => set({ edges }),
  setGraph: (nodes, edges) => set({ nodes, edges }),
  addNode: (node) => set((state) => ({ nodes: [...state.nodes, node] })),
  upsertNodes: (nodes) => set((state) => {
    const map = new Map(state.nodes.map((n) => [n.id, n]))
    for (const n of nodes) map.set(n.id, n)
    return { nodes: Array.from(map.values()) }
  }),
  upsertEdges: (edges) => set((state) => {
    const map = new Map(state.edges.map((e) => [e.id, e]))
    for (const e of edges) map.set(e.id, e)
    return { edges: Array.from(map.values()) }
  }),
  selectNode: (id) => set({ selectedNodeId: id }),
  setSelectedNodeId: (id) => set({ selectedNodeId: id }),
  onNodesChange: (changes) => set((state) => ({ nodes: applyNodeChanges(state.nodes, changes) as AmlNode[] })),
  onEdgesChange: (changes) => set((state) => ({ edges: applyEdgeChanges(state.edges, changes) as AmlEdge[] })),
  onConnect: (connection) => set((state) => ({ edges: addEdge(connection, state.edges) as AmlEdge[] })),
  resetGraph: () => set({ nodes: [], edges: [], selectedNodeId: null }),
}))
