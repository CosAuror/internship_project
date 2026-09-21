import React from 'react';

const LEGEND_ITEMS = [
  { type: 'Product (в наличии)', color: '#3b82f6' },
  { type: 'Product (нет в наличии)', color: '#6b7280' },
  { type: 'Category', color: '#10b981' },
  { type: 'Brand', color: '#f59e0b' },
  { type: 'Supplier', color: '#ef4444' },
  { type: 'RelatedProduct', color: '#8b5cf6' },
];

export const GraphLegend: React.FC = () => (
  <div
    className="absolute bottom-4 left-4 bg-white dark:bg-gray-800 rounded-lg shadow-lg p-3 z-10 text-xs"
    aria-label="Легенда типов узлов"
  >
    <div className="font-semibold text-gray-700 dark:text-gray-300 mb-2">Легенда</div>
    {LEGEND_ITEMS.map((item) => (
      <div key={item.type} className="flex items-center gap-2 mb-1">
        <span
          className="inline-block w-3 h-3 rounded-full"
          style={{ backgroundColor: item.color }}
          aria-hidden="true"
        />
        <span className="text-gray-600 dark:text-gray-400">{item.type}</span>
      </div>
    ))}
  </div>
);
