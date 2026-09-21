/**
 * API client for the Product Graph & RAG Search backend.
 */
import axios, { AxiosInstance } from 'axios';
import type {
  AnalogResponse,
  RelatedResponse,
  SearchResponse,
  SubgraphResponse,
} from '../types/graph';

const BASE_URL = import.meta.env.VITE_API_URL || '';

const apiClient: AxiosInstance = axios.create({
  baseURL: BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const graphApi = {
  getSubgraph: async (
    center: string,
    depth = 2,
    types?: string[],
    relTypes?: string[],
    limit = 100
  ): Promise<SubgraphResponse> => {
    const params: Record<string, string | number> = { center, depth, limit };
    if (types && types.length > 0) params.types = types.join(',');
    if (relTypes && relTypes.length > 0) params.rel_types = relTypes.join(',');
    const response = await apiClient.get<SubgraphResponse>('/api/graph/subgraph', { params });
    return response.data;
  },

  searchNodes: async (q: string, limit = 20): Promise<SearchResponse> => {
    const response = await apiClient.get<SearchResponse>('/api/graph/search', {
      params: { q, limit },
    });
    return response.data;
  },
};

export const ragApi = {
  getRelated: async (
    customerId: string,
    skus: string[],
    limit = 10
  ): Promise<RelatedResponse> => {
    const response = await apiClient.post<RelatedResponse>('/api/recommendations/related', {
      customer_id: customerId,
      skus,
      limit,
    });
    return response.data;
  },

  getAnalogs: async (sku: string, limit = 10): Promise<AnalogResponse> => {
    const response = await apiClient.post<AnalogResponse>('/api/recommendations/analogs', {
      sku,
      limit,
    });
    return response.data;
  },
};

export default apiClient;
