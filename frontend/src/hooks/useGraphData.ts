/**
 * Custom hook for loading and managing graph data.
 * Encapsulates all fetching logic so GraphViewer stays pure.
 */
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { graphApi } from '../api/client';
import type { GraphData, GraphLink, GraphNode } from '../types/graph';

interface UseGraphDataOptions {
  center: string | null;
  depth?: number;
  types?: string[];
  relTypes?: string[];
  limit?: number;
}

interface UseGraphDataResult {
  graphData: GraphData;
  loading: boolean;
  error: string | null;
  expandNode: (nodeId: string, depth?: number) => Promise<void>;
  resetGraph: () => void;
  searchAndCenter: (query: string) => Promise<GraphNode[]>;
}

function mergeGraphData(existing: GraphData, incoming: GraphData): GraphData {
  const nodeMap = new Map<string, GraphNode>();
  existing.nodes.forEach((n) => nodeMap.set(n.id, n));
  incoming.nodes.forEach((n) => {
    if (!nodeMap.has(n.id)) {
      nodeMap.set(n.id, n);
    }
  });

  const linkKey = (l: GraphLink): string => {
    const src = typeof l.source === 'string' ? l.source : l.source.id;
    const tgt = typeof l.target === 'string' ? l.target : l.target.id;
    return `${src}-${l.type}-${tgt}`;
  };

  const linkMap = new Map<string, GraphLink>();
  existing.links.forEach((l) => linkMap.set(linkKey(l), l));
  incoming.links.forEach((l) => {
    const key = linkKey(l);
    if (!linkMap.has(key)) linkMap.set(key, l);
  });

  return {
    nodes: Array.from(nodeMap.values()),
    links: Array.from(linkMap.values()),
  };
}

export function useGraphData({
  center,
  depth = 2,
  types,
  relTypes,
  limit = 100,
}: UseGraphDataOptions): UseGraphDataResult {
  const [graphData, setGraphData] = useState<GraphData>({ nodes: [], links: [] });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const fetchSubgraph = useCallback(
    async (nodeId: string, nodeDepth: number, merge: boolean) => {
      abortRef.current?.abort();
      const controller = new AbortController();
      abortRef.current = controller;

      setLoading(true);
      setError(null);
      try {
        const data = await graphApi.getSubgraph(nodeId, nodeDepth, types, relTypes, limit);
        const incoming: GraphData = { nodes: data.nodes, links: data.links };
        if (merge) {
          setGraphData((prev) => mergeGraphData(prev, incoming));
        } else {
          setGraphData(incoming);
        }
      } catch (err: unknown) {
        if ((err as { name?: string }).name !== 'AbortError') {
          const msg =
            (err as { response?: { data?: { detail?: string } }; message?: string })?.response
              ?.data?.detail ||
            (err as { message?: string })?.message ||
            'Failed to load graph data';
          setError(msg);
        }
      } finally {
        setLoading(false);
      }
    },
    [types, relTypes, limit]
  );

  useEffect(() => {
    if (!center) {
      setGraphData({ nodes: [], links: [] });
      return;
    }
    void fetchSubgraph(center, depth, false);
  }, [center, depth, fetchSubgraph]);

  const expandNode = useCallback(
    async (nodeId: string, expandDepth = 1) => {
      await fetchSubgraph(nodeId, expandDepth, true);
    },
    [fetchSubgraph]
  );

  const resetGraph = useCallback(() => {
    setGraphData({ nodes: [], links: [] });
    setError(null);
  }, []);

  const searchAndCenter = useCallback(async (query: string): Promise<GraphNode[]> => {
    if (!query.trim()) return [];
    try {
      const result = await graphApi.searchNodes(query);
      return result.nodes;
    } catch {
      return [];
    }
  }, []);

  const stableGraphData = useMemo(
    () => graphData,
    [graphData]
  );

  return { graphData: stableGraphData, loading, error, expandNode, resetGraph, searchAndCenter };
}
