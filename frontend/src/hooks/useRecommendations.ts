/**
 * Hook for loading RAG recommendations (related products and analogs).
 */
import { useCallback, useState } from 'react';
import { ragApi } from '../api/client';
import type { AnalogItem, AnalogResponse, RecommendationItem, RelatedResponse } from '../types/graph';

interface UseRecommendationsResult {
  related: RecommendationItem[];
  analogs: AnalogItem[];
  loadingRelated: boolean;
  loadingAnalogs: boolean;
  errorRelated: string | null;
  errorAnalogs: string | null;
  fetchRelated: (customerId: string, skus: string[], limit?: number) => Promise<void>;
  fetchAnalogs: (sku: string, limit?: number) => Promise<void>;
  clearAll: () => void;
}

export function useRecommendations(): UseRecommendationsResult {
  const [related, setRelated] = useState<RecommendationItem[]>([]);
  const [analogs, setAnalogs] = useState<AnalogItem[]>([]);
  const [loadingRelated, setLoadingRelated] = useState(false);
  const [loadingAnalogs, setLoadingAnalogs] = useState(false);
  const [errorRelated, setErrorRelated] = useState<string | null>(null);
  const [errorAnalogs, setErrorAnalogs] = useState<string | null>(null);

  const fetchRelated = useCallback(
    async (customerId: string, skus: string[], limit = 10) => {
      setLoadingRelated(true);
      setErrorRelated(null);
      try {
        const data: RelatedResponse = await ragApi.getRelated(customerId, skus, limit);
        setRelated(data.recommendations);
      } catch (err: unknown) {
        const msg =
          (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
          'Failed to load recommendations';
        setErrorRelated(msg);
        setRelated([]);
      } finally {
        setLoadingRelated(false);
      }
    },
    []
  );

  const fetchAnalogs = useCallback(async (sku: string, limit = 10) => {
    setLoadingAnalogs(true);
    setErrorAnalogs(null);
    try {
      const data: AnalogResponse = await ragApi.getAnalogs(sku, limit);
      setAnalogs(data.analogs);
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
        'Failed to load analogs';
      setErrorAnalogs(msg);
      setAnalogs([]);
    } finally {
      setLoadingAnalogs(false);
    }
  }, []);

  const clearAll = useCallback(() => {
    setRelated([]);
    setAnalogs([]);
    setErrorRelated(null);
    setErrorAnalogs(null);
  }, []);

  return {
    related,
    analogs,
    loadingRelated,
    loadingAnalogs,
    errorRelated,
    errorAnalogs,
    fetchRelated,
    fetchAnalogs,
    clearAll,
  };
}
