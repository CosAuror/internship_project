import React, {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from 'react';
import ForceGraph2D from 'react-force-graph-2d';
import type { GraphData, GraphFiltersState, GraphLink, GraphNode, NodeType } from '../../types/graph';
import { DEFAULT_FILTERS } from '../../types/graph';
import { useGraphData } from '../../hooks/useGraphData';
import { useGraphInteractions } from './useGraphInteractions';
import { GraphLegend } from './GraphLegend';
import { GraphFilters } from './GraphFilters';
import { NodeDetailPanel } from './NodeDetailPanel';

const NODE_TYPE_COLORS: Record<string, string> = {
  Product: '#3b82f6',
  Category: '#10b981',
  Brand: '#f59e0b',
  Supplier: '#ef4444',
  RelatedProduct: '#8b5cf6',
  Customer: '#ec4899',
  Unknown: '#6b7280',
};

const OUT_OF_STOCK_COLOR = '#9ca3af';

const REL_TYPE_COLORS: Record<string, string> = {
  IN_CATEGORY: '#10b981',
  PARENT_OF: '#6ee7b7',
  MADE_BY: '#f59e0b',
  SUPPLIES: '#ef4444',
  HAS_RELATED: '#8b5cf6',
  REFERS_TO: '#c4b5fd',
  ANALOG_OF: '#f97316',
  PURCHASED: '#ec4899',
};

function getNodeColor(node: GraphNode): string {
  if (node.type === 'Product' && node.in_stock === false) {
    return OUT_OF_STOCK_COLOR;
  }
  return NODE_TYPE_COLORS[node.type] ?? NODE_TYPE_COLORS.Unknown;
}

function getLinkColor(link: GraphLink): string {
  return REL_TYPE_COLORS[link.type as string] ?? '#9ca3af';
}

interface GraphViewerProps {
  initialCenter?: string;
  highlightSkus?: string[];
  onNodeSelected?: (node: GraphNode | null) => void;
  onFetchRelated?: (sku: string) => void;
  onFetchAnalogs?: (sku: string) => void;
}

export const GraphViewer: React.FC<GraphViewerProps> = ({
  initialCenter,
  highlightSkus = [],
  onNodeSelected,
  onFetchRelated,
  onFetchAnalogs,
}) => {
  const graphRef = useRef<{ centerAt: (x: number, y: number, ms: number) => void; zoom: (level: number, ms: number) => void; zoomToFit: (ms: number) => void } | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const [dimensions, setDimensions] = useState({ width: 800, height: 600 });

  const [filters, setFilters] = useState<GraphFiltersState>(DEFAULT_FILTERS);
  const [centerSku, setCenterSku] = useState(initialCenter ?? '');
  const [activeCenterSku, setActiveCenterSku] = useState(initialCenter ?? '');
  const [searchResults, setSearchResults] = useState<GraphNode[]>([]);
  const [showSearchResults, setShowSearchResults] = useState(false);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;
    const observer = new ResizeObserver((entries) => {
      const entry = entries[0];
      setDimensions({
        width: entry.contentRect.width,
        height: entry.contentRect.height,
      });
    });
    observer.observe(container);
    return () => observer.disconnect();
  }, []);

  const { graphData, loading, error, expandNode, searchAndCenter } = useGraphData({
    center: activeCenterSku || null,
    depth: filters.depth,
    types: filters.nodeTypes.length > 0 ? filters.nodeTypes : undefined,
    relTypes: filters.relTypes.length > 0 ? filters.relTypes : undefined,
    limit: 150,
  });

  const neighborMap = useMemo(() => {
    const map = new Map<string, Set<string>>();
    graphData.nodes.forEach((n) => map.set(n.id, new Set()));
    graphData.links.forEach((link) => {
      const src = typeof link.source === 'string' ? link.source : link.source.id;
      const tgt = typeof link.target === 'string' ? link.target : link.target.id;
      map.get(src)?.add(tgt);
      map.get(tgt)?.add(src);
    });
    return map;
  }, [graphData]);

  const getNeighborIds = useCallback(
    (nodeId: string): Set<string> => new Set(neighborMap.get(nodeId) ?? []),
    [neighborMap]
  );

  const {
    selectedNode,
    tooltip,
    highlightedNodeIds,
    handleNodeHover,
    handleNodeClick,
    handleBackgroundClick,
    clearSelection,
  } = useGraphInteractions(getNeighborIds);

  useEffect(() => {
    onNodeSelected?.(selectedNode);
  }, [selectedNode, onNodeSelected]);

  const filteredGraphData = useMemo((): GraphData => {
    let nodes = graphData.nodes;
    if (filters.nodeTypes.length > 0) {
      nodes = nodes.filter((n) => filters.nodeTypes.includes(n.type as NodeType));
    }
    if (filters.onlyInStock) {
      nodes = nodes.filter((n) => n.type !== 'Product' || n.in_stock === true);
    }
    const nodeIds = new Set(nodes.map((n) => n.id));
    const links = graphData.links.filter((l) => {
      const src = typeof l.source === 'string' ? l.source : l.source.id;
      const tgt = typeof l.target === 'string' ? l.target : l.target.id;
      return nodeIds.has(src) && nodeIds.has(tgt);
    });
    return { nodes, links };
  }, [graphData, filters.nodeTypes, filters.onlyInStock]);

  const isLargeGraph = filteredGraphData.nodes.length > 800;

  const nodeCanvasObject = useCallback(
    (node: GraphNode, ctx: CanvasRenderingContext2D, globalScale: number) => {
      const isHighlighted = highlightedNodeIds.size === 0 || highlightedNodeIds.has(node.id);
      const isRagHighlight = highlightSkus.includes(node.id);
      const isSelected = selectedNode?.id === node.id;
      const color = getNodeColor(node);
      const radius = (node.val ?? 1) * 3 + 2;

      ctx.save();

      if (highlightedNodeIds.size > 0 && !isHighlighted) {
        ctx.globalAlpha = 0.2;
      }

      if (isRagHighlight) {
        ctx.shadowColor = '#f59e0b';
        ctx.shadowBlur = 12;
      }

      if (isSelected) {
        ctx.beginPath();
        ctx.arc(node.x ?? 0, node.y ?? 0, radius + 3, 0, 2 * Math.PI);
        ctx.strokeStyle = '#1d4ed8';
        ctx.lineWidth = 2;
        ctx.stroke();
      }

      const x = node.x ?? 0;
      const y = node.y ?? 0;

      ctx.fillStyle = color;
      ctx.beginPath();

      switch (node.type) {
        case 'Category':
          ctx.moveTo(x, y - radius * 1.3);
          ctx.lineTo(x + radius * 1.1, y);
          ctx.lineTo(x, y + radius * 1.3);
          ctx.lineTo(x - radius * 1.1, y);
          ctx.closePath();
          break;
        case 'Brand':
          for (let i = 0; i < 5; i++) {
            const angle = (i * 4 * Math.PI) / 5 - Math.PI / 2;
            const r = i % 2 === 0 ? radius * 1.3 : radius * 0.6;
            if (i === 0) ctx.moveTo(x + r * Math.cos(angle), y + r * Math.sin(angle));
            else ctx.lineTo(x + r * Math.cos(angle), y + r * Math.sin(angle));
          }
          ctx.closePath();
          break;
        case 'Supplier':
          ctx.moveTo(x, y - radius * 1.3);
          ctx.lineTo(x + radius * 1.1, y + radius);
          ctx.lineTo(x - radius * 1.1, y + radius);
          ctx.closePath();
          break;
        default:
          ctx.arc(x, y, radius, 0, 2 * Math.PI);
          break;
      }

      ctx.fill();

      if (node.type === 'Product' && node.in_stock === false) {
        ctx.strokeStyle = '#ef4444';
        ctx.lineWidth = 1.5;
        ctx.stroke();
      }

      const LABEL_ZOOM_THRESHOLD = isLargeGraph ? 3 : 1.5;
      if (globalScale >= LABEL_ZOOM_THRESHOLD) {
        const fontSize = Math.max(8, 12 / globalScale);
        ctx.font = `${fontSize}px sans-serif`;
        ctx.textAlign = 'center';
        ctx.textBaseline = 'top';
        ctx.fillStyle = '#1f2937';
        const maxLen = 20;
        const label =
          node.label.length > maxLen ? node.label.slice(0, maxLen - 1) + '\u2026' : node.label;
        ctx.fillText(label, x, y + radius + 2);
      }

      ctx.restore();
    },
    [highlightedNodeIds, highlightSkus, selectedNode, isLargeGraph]
  );

  const handleSearch = useCallback(
    async (query: string) => {
      const results = await searchAndCenter(query);
      setSearchResults(results);
      setShowSearchResults(results.length > 0);
    },
    [searchAndCenter]
  );

  const handleSearchResultClick = useCallback((node: GraphNode) => {
    setActiveCenterSku(node.id);
    setCenterSku(node.id);
    setShowSearchResults(false);
    setSearchResults([]);
  }, []);

  const handleDoubleClick = useCallback(
    (node: GraphNode) => {
      void expandNode(node.id, 1);
    },
    [expandNode]
  );

  const handleFitView = useCallback(() => {
    graphRef.current?.zoomToFit(400);
  }, []);

  return (
    <div className="flex gap-4 h-full">
      <div className="w-56 shrink-0">
        <GraphFilters
          filters={filters}
          onFiltersChange={setFilters}
          centerSku={centerSku}
          onCenterChange={(sku) => {
            setCenterSku(sku);
          }}
          onSearch={handleSearch}
        />

        <button
          onClick={() => {
            clearSelection();
            setActiveCenterSku(centerSku);
          }}
          className="mt-2 w-full text-sm bg-blue-600 hover:bg-blue-700 text-white rounded px-3 py-2 transition-colors"
          disabled={!centerSku}
          aria-label="Загрузить граф"
        >
          Загрузить граф
        </button>

        <button
          onClick={handleFitView}
          className="mt-2 w-full text-sm bg-gray-100 dark:bg-gray-700 hover:bg-gray-200 text-gray-700 dark:text-gray-300 rounded px-3 py-2 transition-colors"
          aria-label="Уместить граф на экране"
        >
          ⛶ Fit to view
        </button>
      </div>

      <div className="flex-1 relative" ref={containerRef}>
        <div className="absolute top-2 left-2 z-10 flex items-center gap-2">
          {loading && (
            <div
              className="bg-blue-50 dark:bg-blue-900 text-blue-700 dark:text-blue-300 text-xs px-3 py-1 rounded-full shadow"
              role="status"
              aria-live="polite"
            >
              ⏳ Загрузка...
            </div>
          )}
          {!loading && filteredGraphData.nodes.length > 0 && (
            <div className="bg-white dark:bg-gray-800 text-gray-600 dark:text-gray-400 text-xs px-3 py-1 rounded-full shadow">
              {filteredGraphData.nodes.length} узлов · {filteredGraphData.links.length} связей
            </div>
          )}
        </div>

        {error && (
          <div
            className="absolute inset-0 flex items-center justify-center z-20"
            role="alert"
          >
            <div className="bg-red-50 dark:bg-red-900/30 border border-red-200 text-red-700 dark:text-red-300 rounded-lg p-4 max-w-sm text-sm">
              <strong>Ошибка:</strong> {error}
            </div>
          </div>
        )}

        {!loading && !error && filteredGraphData.nodes.length === 0 && activeCenterSku && (
          <div
            className="absolute inset-0 flex items-center justify-center"
            role="status"
          >
            <div className="text-gray-400 dark:text-gray-600 text-sm text-center">
              <div className="text-4xl mb-2">🔍</div>
              <div>Узел «{activeCenterSku}» не найден</div>
            </div>
          </div>
        )}

        {!loading && !activeCenterSku && (
          <div className="absolute inset-0 flex items-center justify-center">
            <div className="text-gray-400 dark:text-gray-600 text-sm text-center">
              <div className="text-4xl mb-2">🗂️</div>
              <div>Введите SKU или ID узла и нажмите «Загрузить»</div>
            </div>
          </div>
        )}

        {filteredGraphData.nodes.length > 0 && (
          <ForceGraph2D
            ref={graphRef as React.Ref<unknown>}
            graphData={filteredGraphData}
            width={dimensions.width}
            height={dimensions.height}
            nodeId="id"
            nodeLabel=""
            nodeCanvasObject={nodeCanvasObject as (node: object, ctx: CanvasRenderingContext2D, scale: number) => void}
            nodeCanvasObjectMode={() => 'replace'}
            linkColor={(link) => getLinkColor(link as GraphLink)}
            linkWidth={(link) => Math.max(0.5, ((link as GraphLink).weight ?? 1) * 1.5)}
            linkDirectionalArrowLength={4}
            linkDirectionalArrowRelPos={1}
            linkCurvature={0.1}
            onNodeClick={(node) => handleNodeClick(node as GraphNode)}
            onNodeHover={(node) => handleNodeHover((node as GraphNode | null))}
            onNodeRightClick={(node) => handleDoubleClick(node as GraphNode)}
            onBackgroundClick={handleBackgroundClick}
            cooldownTicks={isLargeGraph ? 50 : 150}
            d3AlphaDecay={isLargeGraph ? 0.05 : 0.02}
            d3VelocityDecay={isLargeGraph ? 0.6 : 0.4}
            enableNodeDrag
            enableZoomInteraction
            enablePanInteraction
          />
        )}

        {tooltip.node && (
          <div
            className="absolute top-12 right-4 pointer-events-none z-20"
            role="tooltip"
            aria-label={`Информация об узле ${tooltip.node.label}`}
          >
            <div className="bg-gray-900 text-white text-xs rounded-lg shadow-xl p-3 max-w-xs">
              <div className="font-semibold mb-1">{tooltip.node.label}</div>
              <div className="text-gray-300 text-xs">{tooltip.node.type}</div>
              {tooltip.node.type === 'Product' && (
                <>
                  <div className="text-gray-300">
                    Цена: {Number(tooltip.node.properties.price ?? 0).toLocaleString('ru-RU')} ₽
                  </div>
                  <div
                    className={`text-xs mt-0.5 ${
                      tooltip.node.in_stock ? 'text-green-400' : 'text-red-400'
                    }`}
                  >
                    {tooltip.node.in_stock ? 'В наличии' : 'Нет в наличии'}
                  </div>
                </>
              )}
            </div>
          </div>
        )}

        {showSearchResults && searchResults.length > 0 && (
          <div className="absolute top-10 left-60 z-30 bg-white dark:bg-gray-800 rounded-lg shadow-xl border border-gray-200 dark:border-gray-700 max-h-60 overflow-y-auto">
            {searchResults.map((node) => (
              <button
                key={node.id}
                onClick={() => handleSearchResultClick(node)}
                className="w-full text-left px-4 py-2 text-sm hover:bg-gray-50 dark:hover:bg-gray-700 text-gray-800 dark:text-gray-200 border-b border-gray-100 dark:border-gray-700 last:border-0"
              >
                <span className="font-medium">{node.label}</span>
                <span className="ml-2 text-xs text-gray-400">{node.type} · {node.id}</span>
              </button>
            ))}
          </div>
        )}

        <GraphLegend />
      </div>

      {selectedNode && (
        <div className="w-80 shrink-0">
          <NodeDetailPanel
            node={selectedNode}
            onClose={clearSelection}
            onExpand={(id) => void expandNode(id, 1)}
            onFetchRelated={onFetchRelated}
            onFetchAnalogs={onFetchAnalogs}
          />
        </div>
      )}
    </div>
  );
};
