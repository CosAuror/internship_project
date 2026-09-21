/**
 * Hook encapsulating graph interaction state:
 * hover highlighting, selected node, tooltip position.
 */
import { useCallback, useState } from 'react';
import type { GraphNode } from '../../types/graph';

interface TooltipState {
  node: GraphNode | null;
  x: number;
  y: number;
}

interface UseGraphInteractionsResult {
  hoveredNode: GraphNode | null;
  selectedNode: GraphNode | null;
  tooltip: TooltipState;
  highlightedNodeIds: Set<string>;
  handleNodeHover: (node: GraphNode | null) => void;
  handleNodeClick: (node: GraphNode) => void;
  handleBackgroundClick: () => void;
  clearSelection: () => void;
}

export function useGraphInteractions(
  getNeighborIds: (nodeId: string) => Set<string>
): UseGraphInteractionsResult {
  const [hoveredNode, setHoveredNode] = useState<GraphNode | null>(null);
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [tooltip, setTooltip] = useState<TooltipState>({ node: null, x: 0, y: 0 });
  const [highlightedNodeIds, setHighlightedNodeIds] = useState<Set<string>>(new Set());

  const handleNodeHover = useCallback(
    (node: GraphNode | null) => {
      setHoveredNode(node);
      if (node) {
        const neighbors = getNeighborIds(node.id);
        neighbors.add(node.id);
        setHighlightedNodeIds(neighbors);
        setTooltip({ node, x: 0, y: 0 });
      } else {
        setHighlightedNodeIds(new Set());
        setTooltip({ node: null, x: 0, y: 0 });
      }
    },
    [getNeighborIds]
  );

  const handleNodeClick = useCallback((node: GraphNode) => {
    setSelectedNode((prev) => (prev?.id === node.id ? null : node));
  }, []);

  const handleBackgroundClick = useCallback(() => {
    setSelectedNode(null);
    setHighlightedNodeIds(new Set());
    setTooltip({ node: null, x: 0, y: 0 });
  }, []);

  const clearSelection = useCallback(() => {
    setSelectedNode(null);
    setHoveredNode(null);
    setHighlightedNodeIds(new Set());
    setTooltip({ node: null, x: 0, y: 0 });
  }, []);

  return {
    hoveredNode,
    selectedNode,
    tooltip,
    highlightedNodeIds,
    handleNodeHover,
    handleNodeClick,
    handleBackgroundClick,
    clearSelection,
  };
}
