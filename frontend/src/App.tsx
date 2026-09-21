import React, { useCallback, useState } from 'react';
import { GraphViewer } from './components/GraphViewer/GraphViewer';
import { RecommendationPanel } from './components/RecommendationPanel';
import { useRecommendations } from './hooks/useRecommendations';
import type { GraphNode } from './types/graph';

const DEFAULT_CUSTOMER_ID = 'cust-0001';

export const App: React.FC = () => {
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [customerId, setCustomerId] = useState(DEFAULT_CUSTOMER_ID);
  const [highlightSkus, setHighlightSkus] = useState<string[]>([]);

  const {
    related,
    analogs,
    loadingRelated,
    loadingAnalogs,
    errorRelated,
    errorAnalogs,
    fetchRelated,
    fetchAnalogs,
    clearAll,
  } = useRecommendations();

  const handleNodeSelected = useCallback(
    (node: GraphNode | null) => {
      setSelectedNode(node);
      clearAll();
      setHighlightSkus([]);
    },
    [clearAll]
  );

  const handleFetchRelated = useCallback(
    (sku: string) => {
      void fetchRelated(customerId, [sku]);
    },
    [customerId, fetchRelated]
  );

  const handleFetchAnalogs = useCallback(
    (sku: string) => {
      void fetchAnalogs(sku);
    },
    [fetchAnalogs]
  );

  return (
    <div className="flex flex-col h-screen bg-gray-50 dark:bg-gray-900">
      <header className="bg-white dark:bg-gray-800 shadow-sm px-6 py-3 flex items-center justify-between shrink-0">
        <h1 className="text-lg font-bold text-gray-800 dark:text-white">
          Граф товаров и RAG-поиск
        </h1>
        <span className="text-xs text-gray-400">
          Интерактивная визуализация с гибридными рекомендациями
        </span>
      </header>

      <main className="flex-1 flex gap-0 overflow-hidden p-4">
        <div className="flex-1 overflow-hidden">
          <GraphViewer
            highlightSkus={highlightSkus}
            onNodeSelected={handleNodeSelected}
            onFetchRelated={handleFetchRelated}
            onFetchAnalogs={handleFetchAnalogs}
          />
        </div>

        <div className="w-72 shrink-0 ml-4 flex flex-col gap-4 overflow-y-auto">
          {selectedNode && selectedNode.type === 'Product' && (
            <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-4">
              <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-3">
                {selectedNode.label}
                {selectedNode.in_stock === false && (
                  <span className="ml-2 text-xs text-red-500">— нет в наличии</span>
                )}
              </h3>
              <div className="space-y-2">
                <button
                  onClick={() => handleFetchRelated(selectedNode.id)}
                  className="w-full text-xs bg-blue-50 hover:bg-blue-100 text-blue-700 rounded px-3 py-2 transition-colors"
                  disabled={loadingRelated}
                  aria-label="Получить сопутствующие товары"
                >
                  {loadingRelated ? 'Загрузка...' : '🔗 Сопутствующие'}
                </button>
                <button
                  onClick={() => handleFetchAnalogs(selectedNode.id)}
                  className={`w-full text-xs rounded px-3 py-2 transition-colors ${
                    selectedNode.in_stock === false
                      ? 'bg-red-50 hover:bg-red-100 text-red-700 font-medium'
                      : 'bg-gray-50 hover:bg-gray-100 text-gray-600'
                  }`}
                  disabled={loadingAnalogs}
                  aria-label="Получить аналоги"
                >
                  {loadingAnalogs
                    ? 'Загрузка...'
                    : selectedNode.in_stock === false
                    ? '🔍 Найти аналоги!'
                    : '🔍 Аналоги'}
                </button>
              </div>
            </div>
          )}

          {(related.length > 0 || analogs.length > 0 || loadingRelated || loadingAnalogs) && (
            <RecommendationPanel
              customerId={customerId}
              onCustomerIdChange={setCustomerId}
              related={related}
              analogs={analogs}
              loadingRelated={loadingRelated}
              loadingAnalogs={loadingAnalogs}
              errorRelated={errorRelated}
              errorAnalogs={errorAnalogs}
              onHighlightSkus={setHighlightSkus}
            />
          )}

          <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-4">
            <label
              htmlFor="global-customer-id"
              className="block text-xs text-gray-500 mb-1"
            >
              ID покупателя (персонализация)
            </label>
            <input
              id="global-customer-id"
              type="text"
              value={customerId}
              onChange={(e) => setCustomerId(e.target.value)}
              className="w-full text-sm border rounded px-2 py-1 dark:bg-gray-700 dark:border-gray-600 dark:text-white"
              aria-label="ID покупателя для персонализации"
            />
          </div>
        </div>
      </main>
    </div>
  );
};

export default App;
