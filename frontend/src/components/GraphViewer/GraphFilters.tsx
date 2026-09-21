import React from 'react';
import type { GraphFiltersState, NodeType } from '../../types/graph';

const ALL_NODE_TYPES: NodeType[] = ['Product', 'Category', 'Brand', 'Supplier', 'RelatedProduct'];

interface GraphFiltersProps {
  filters: GraphFiltersState;
  onFiltersChange: (filters: GraphFiltersState) => void;
  centerSku: string;
  onCenterChange: (sku: string) => void;
  onSearch: (query: string) => void;
}

export const GraphFilters: React.FC<GraphFiltersProps> = ({
  filters,
  onFiltersChange,
  centerSku,
  onCenterChange,
  onSearch,
}) => {
  const toggleNodeType = (type: NodeType) => {
    const current = filters.nodeTypes;
    const updated = current.includes(type)
      ? current.filter((t) => t !== type)
      : [...current, type];
    onFiltersChange({ ...filters, nodeTypes: updated });
  };

  return (
    <div
      className="bg-white dark:bg-gray-800 rounded-lg shadow p-4 space-y-4"
      role="region"
      aria-label="Фильтры графа"
    >
      <h2 className="text-sm font-semibold text-gray-700 dark:text-gray-300">Фильтры</h2>

      <div>
        <label
          htmlFor="center-sku"
          className="block text-xs text-gray-500 dark:text-gray-400 mb-1"
        >
          Центральный узел (SKU / ID)
        </label>
        <input
          id="center-sku"
          type="text"
          value={centerSku}
          onChange={(e) => onCenterChange(e.target.value)}
          className="w-full text-sm border rounded px-2 py-1 dark:bg-gray-700 dark:border-gray-600 dark:text-white"
          placeholder="напр. ANDR-00001"
          aria-label="SKU центрального узла"
        />
      </div>

      <div>
        <label
          htmlFor="graph-search"
          className="block text-xs text-gray-500 dark:text-gray-400 mb-1"
        >
          Поиск узла
        </label>
        <input
          id="graph-search"
          type="search"
          className="w-full text-sm border rounded px-2 py-1 dark:bg-gray-700 dark:border-gray-600 dark:text-white"
          placeholder="Samsung, Наушники..."
          aria-label="Поиск узла в графе"
          onKeyDown={(e) => {
            if (e.key === 'Enter') onSearch((e.target as HTMLInputElement).value);
          }}
        />
      </div>

      <div>
        <label
          htmlFor="depth-slider"
          className="block text-xs text-gray-500 dark:text-gray-400 mb-1"
        >
          Глубина обхода: {filters.depth}
        </label>
        <input
          id="depth-slider"
          type="range"
          min={1}
          max={3}
          value={filters.depth}
          onChange={(e) =>
            onFiltersChange({ ...filters, depth: parseInt(e.target.value, 10) })
          }
          className="w-full"
          aria-label="Глубина обхода графа"
        />
      </div>

      <label className="flex items-center gap-2 cursor-pointer">
        <input
          type="checkbox"
          checked={filters.onlyInStock}
          onChange={(e) => onFiltersChange({ ...filters, onlyInStock: e.target.checked })}
          aria-label="Показывать только товары в наличии"
        />
        <span className="text-xs text-gray-600 dark:text-gray-400">Только в наличии</span>
      </label>

      <div>
        <div className="text-xs text-gray-500 dark:text-gray-400 mb-2">Типы узлов:</div>
        <div className="space-y-1" role="group" aria-label="Фильтры типов узлов">
          {ALL_NODE_TYPES.map((type) => (
            <label key={type} className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={filters.nodeTypes.includes(type)}
                onChange={() => toggleNodeType(type)}
                aria-label={`Тип узла ${type}`}
              />
              <span className="text-xs text-gray-600 dark:text-gray-400">{type}</span>
            </label>
          ))}
        </div>
      </div>
    </div>
  );
};
