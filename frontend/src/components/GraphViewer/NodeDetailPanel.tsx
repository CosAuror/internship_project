import React from 'react';
import type { GraphNode } from '../../types/graph';

interface NodeDetailPanelProps {
  node: GraphNode;
  onClose: () => void;
  onFetchRelated?: (sku: string) => void;
  onFetchAnalogs?: (sku: string) => void;
  onExpand?: (nodeId: string) => void;
}

const NODE_TYPE_COLORS: Record<string, string> = {
  Product: '#3b82f6',
  Category: '#10b981',
  Brand: '#f59e0b',
  Supplier: '#ef4444',
  RelatedProduct: '#8b5cf6',
  Customer: '#ec4899',
  Unknown: '#6b7280',
};

function formatValue(value: unknown): string {
  if (value === null || value === undefined) return '—';
  if (typeof value === 'boolean') return value ? 'Да' : 'Нет';
  if (typeof value === 'number') {
    if (Number.isInteger(value)) return value.toLocaleString('ru-RU');
    return value.toFixed(2);
  }
  const str = String(value);
  return str.length > 60 ? str.slice(0, 57) + '...' : str;
}

export const NodeDetailPanel: React.FC<NodeDetailPanelProps> = ({
  node,
  onClose,
  onFetchRelated,
  onFetchAnalogs,
  onExpand,
}) => {
  const props = node.properties;
  const isProduct = node.type === 'Product';
  const isOutOfStock = isProduct && node.in_stock === false;

  return (
    <div
      className="bg-white dark:bg-gray-800 rounded-lg shadow-xl p-4 w-80 overflow-y-auto max-h-[80vh]"
      role="dialog"
      aria-label="Детали узла"
      aria-modal="false"
    >
      <div className="flex justify-between items-start mb-3">
        <div>
          <span
            className="inline-block text-xs font-medium px-2 py-0.5 rounded"
            style={{
              backgroundColor: (NODE_TYPE_COLORS[node.type] || '#6b7280') + '33',
              color: NODE_TYPE_COLORS[node.type] || '#6b7280',
            }}
          >
            {node.type}
          </span>
          {isOutOfStock && (
            <span className="ml-2 inline-block text-xs font-medium px-2 py-0.5 rounded bg-red-100 text-red-600">
              Нет в наличии
            </span>
          )}
        </div>
        <button
          onClick={onClose}
          className="text-gray-400 hover:text-gray-600 dark:hover:text-gray-200 text-lg leading-none"
          aria-label="Закрыть панель"
        >
          ×
        </button>
      </div>

      <h3 className="text-sm font-semibold text-gray-800 dark:text-white mb-3">
        {node.label}
      </h3>

      <div className="space-y-1.5 mb-4">
        {Object.entries(props)
          .filter(([k]) => !['embedding', 'description'].includes(k))
          .slice(0, 10)
          .map(([key, value]) => (
            <div key={key} className="flex justify-between text-xs gap-2">
              <span className="text-gray-500 dark:text-gray-400 font-medium shrink-0">{key}:</span>
              <span className="text-gray-700 dark:text-gray-300 text-right truncate">
                {formatValue(value)}
              </span>
            </div>
          ))}
      </div>

      <div className="space-y-2">
        {onExpand && (
          <button
            onClick={() => onExpand(node.id)}
            className="w-full text-xs bg-gray-100 dark:bg-gray-700 hover:bg-gray-200 dark:hover:bg-gray-600 text-gray-700 dark:text-gray-300 rounded px-3 py-2 transition-colors"
            aria-label="Развернуть соседние узлы"
          >
            ⇄ Развернуть соседей
          </button>
        )}
        {isProduct && onFetchRelated && (
          <button
            onClick={() => onFetchRelated(node.id)}
            className="w-full text-xs bg-blue-50 dark:bg-blue-900/30 hover:bg-blue-100 dark:hover:bg-blue-900/50 text-blue-700 dark:text-blue-300 rounded px-3 py-2 transition-colors"
            aria-label="Показать сопутствующие товары"
          >
            🔗 Сопутствующие
          </button>
        )}
        {isProduct && onFetchAnalogs && (
          <button
            onClick={() => onFetchAnalogs(node.id)}
            className={`w-full text-xs rounded px-3 py-2 transition-colors ${
              isOutOfStock
                ? 'bg-red-50 dark:bg-red-900/30 hover:bg-red-100 text-red-700 dark:text-red-300 font-medium'
                : 'bg-gray-50 dark:bg-gray-700 hover:bg-gray-100 text-gray-600 dark:text-gray-400'
            }`}
            aria-label="Поиск аналогов"
          >
            {isOutOfStock ? '🔍 Найти аналоги!' : '🔍 Аналоги'}
          </button>
        )}
      </div>
    </div>
  );
};
