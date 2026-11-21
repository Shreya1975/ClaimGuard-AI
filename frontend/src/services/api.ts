import axios from 'axios';
import { 
  User, 
  Claim, 
  FNOLData,
  FNOLResponse,
  DocumentDetail, 
  AgentFinding, 
  RiskAssessment, 
  InvestigationReport, 
  ClaimComplexity,
  AnomalyAnalysis,
  EvidenceLineageNode,
  DashboardStats, 
  AuditLogItem 
} from '../types';

const api = axios.create({
  baseURL: '/api',
});

// Request interceptor to attach JWT token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('claimguard_token');
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Response interceptor to handle 401s
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('claimguard_token');
      localStorage.removeItem('claimguard_user');
      if (window.location.pathname !== '/login' && window.location.pathname !== '/register') {
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

export const authService = {
  login: async (email: string, password: string) => {
    const res = await api.post('/auth/login', { email, password });
    return res.data;
  },
  register: async (email: string, password: string, full_name: string, role: string) => {
    const res = await api.post('/auth/register', { email, password, full_name, role });
    return res.data;
  },
  getCurrentUser: async (): Promise<User> => {
    const res = await api.get('/auth/me');
    return res.data;
  }
};

export const claimsService = {
  list: async (params?: { category?: string; status?: string; search?: string }): Promise<Claim[]> => {
    const res = await api.get('/claims', { params });
    return res.data;
  },
  getById: async (id: number | string): Promise<Claim> => {
    const res = await api.get(`/claims/${id}`);
    return res.data;
  },
  submitFNOL: async (data: FNOLData): Promise<FNOLResponse> => {
    const res = await api.post('/claims/fnol', data);
    return res.data;
  },
  create: async (data: any): Promise<Claim> => {
    const res = await api.post('/claims', data);
    return res.data;
  },
  update: async (id: number | string, data: any): Promise<Claim> => {
    const res = await api.put(`/claims/${id}`, data);
    return res.data;
  },
  delete: async (id: number | string) => {
    const res = await api.delete(`/claims/${id}`);
    return res.data;
  },
  getComplexity: async (id: number | string): Promise<ClaimComplexity> => {
    const res = await api.get(`/claims/${id}/complexity`);
    return res.data;
  },
  getAnomalyAnalysis: async (id: number | string): Promise<AnomalyAnalysis> => {
    const res = await api.get(`/claims/${id}/anomaly`);
    return res.data;
  },
  getEvidenceLineage: async (id: number | string): Promise<EvidenceLineageNode> => {
    const res = await api.get(`/claims/${id}/evidence-lineage`);
    return res.data;
  }
};

export const documentsService = {
  upload: async (claimId: number | string, files: File[], documentType: string = 'other'): Promise<DocumentDetail[]> => {
    const formData = new FormData();
    files.forEach(f => formData.append('files', f));
    formData.append('document_type', documentType);
    const res = await api.post(`/claims/${claimId}/documents`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
    return res.data;
  },
  list: async (claimId: number | string): Promise<DocumentDetail[]> => {
    const res = await api.get(`/claims/${claimId}/documents`);
    return res.data;
  },
  delete: async (docId: number | string) => {
    const res = await api.delete(`/documents/${docId}`);
    return res.data;
  }
};

export const investigationService = {
  trigger: async (claimId: number | string) => {
    const res = await api.post(`/claims/${claimId}/investigate`);
    return res.data;
  },
  getStatus: async (claimId: number | string) => {
    const res = await api.get(`/claims/${claimId}/investigation`);
    return res.data;
  },
  getFindings: async (claimId: number | string): Promise<AgentFinding[]> => {
    const res = await api.get(`/claims/${claimId}/findings`);
    return res.data;
  },
  updateFinding: async (claimId: number | string, findingId: number, action: 'accept' | 'dispute' | 'resolve', comment?: string): Promise<AgentFinding> => {
    const res = await api.patch(`/claims/${claimId}/findings/${findingId}`, { action, comment });
    return res.data;
  },
  getRiskAssessment: async (claimId: number | string): Promise<RiskAssessment> => {
    const res = await api.get(`/claims/${claimId}/risk-assessment`);
    return res.data;
  },
  getReport: async (claimId: number | string): Promise<InvestigationReport> => {
    const res = await api.get(`/claims/${claimId}/report`);
    return res.data;
  }
};

export const reviewService = {
  submitDecision: async (claimId: number | string, data: { decision_type: string; notes: string; requested_items?: string[] }) => {
    const res = await api.post(`/claims/${claimId}/review`, data);
    return res.data;
  },
  requestInformation: async (claimId: number | string, data: { notes: string; requested_items: string[] }) => {
    const res = await api.post(`/claims/${claimId}/request-information`, { ...data, decision_type: 'request_info' });
    return res.data;
  },
  escalate: async (claimId: number | string, data: { notes: string }) => {
    const res = await api.post(`/claims/${claimId}/escalate`, { ...data, decision_type: 'escalate' });
    return res.data;
  },
  resolveFinding: async (claimId: number | string, findingId: number, notes: string) => {
    const res = await api.patch(`/claims/${claimId}/findings/${findingId}`, { action: 'resolve', comment: notes });
    return res.data;
  },
  disputeFinding: async (claimId: number | string, findingId: number, notes: string) => {
    const res = await api.patch(`/claims/${claimId}/findings/${findingId}`, { action: 'dispute', comment: notes });
    return res.data;
  }
};

export const dashboardService = {
  getStatistics: async (): Promise<DashboardStats> => {
    const res = await api.get('/dashboard/statistics');
    return res.data;
  },
  getRecentClaims: async (): Promise<Claim[]> => {
    const res = await api.get('/dashboard/recent-claims');
    return res.data;
  }
};

export const auditService = {
  getLogs: async (claimId: number | string): Promise<AuditLogItem[]> => {
    const res = await api.get(`/claims/${claimId}/audit-logs`);
    return res.data;
  }
};

export default api;
