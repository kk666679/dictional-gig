import { create } from 'zustand';

export interface Alert {
  id: string;
  type: string;
  customer: string;
  risk: number;
  status: 'New' | 'Under Review' | 'Escalated' | 'Closed';
  time: string;
  assigned: string;
}

interface AlertState {
  alerts: Alert[];
  filterStatus: string | null;
  setFilter: (status: string | null) => void;
  updateAlertStatus: (id: string, status: Alert['status']) => void;
}

export const useAlertStore = create<AlertState>((set) => ({
  alerts: [
    { id: 'ALT-78491', type: 'Structuring', customer: 'Michael Johnson', risk: 89, status: 'New', time: '2m ago', assigned: 'Unassigned' },
    { id: 'ALT-78490', type: 'High Velocity', customer: 'Global Tech Ltd.', risk: 75, status: 'Under Review', time: '5m ago', assigned: 'J. Smith' },
    { id: 'ALT-78489', type: 'Sanctions Match', customer: 'Maria Garcia', risk: 92, status: 'Escalated', time: '12m ago', assigned: 'A. Doe' },
    { id: 'ALT-78488', type: 'PEP Match', customer: 'Ahmed Hassan', risk: 85, status: 'New', time: '18m ago', assigned: 'Unassigned' },
    { id: 'ALT-78487', type: 'Unusual Pattern', customer: 'Sophia Williams', risk: 60, status: 'Closed', time: '25m ago', assigned: 'T. Wright' },
  ],
  filterStatus: null,
  setFilter: (status) => set({ filterStatus: status }),
  updateAlertStatus: (id, status) => set((state) => ({
    alerts: state.alerts.map(a => a.id === id ? { ...a, status } : a)
  })),
}));
