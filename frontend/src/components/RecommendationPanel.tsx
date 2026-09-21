import React from 'react';
import type { AnalogItem, RecommendationItem } from '../types/graph';

interface RecommendationPanelProps {
  customerId: string;
  onCustomerIdChange: (id: string) => void;
  related: RecommendationItem[];
  analogs: AnalogItem[];
  loadingRelated: boolean;
  loadingAnalogs: boolean;
  errorRelated: string | null;
  errorAnalogs: string | null;
  onHighlightSkus: (skus: string[]) => void;
}

export const RecommendationPanel: React.FC<RecommendationPanelProps> = ({
  customerId,
  onCustomerIdChange,
  related,
  analogs,
  loadingRelated,
  loadingAnalogs,
  errorRelated,
  errorAnalogs,
  onHighlightSkus,
}) => {
  return (
    <div
      className="bg-white dark:bg-gray-800 rounded-lg shadow p-4 space-y-4 overflow-y-auto"
      role="region"
      aria-label="Рекомендации"
    >
      <h2 className="text-sm font-semibold text-gray-700 dark:text-gray-300">Рекомендации</h2>

      <div>
        <label
          htmlFor="customer-id"
          className="block text-xs text-gray-500 dark:text-gray-400 mb-1"
        >
          ID покупателя
        </label>
        <input
          id="customer-id"
          type="text"
          value={customerId}
          onChange={(e) => onCustomerIdChange(e.target.value)}
          className="w-full text-sm border rounded px-2 py-1 dark:bg-gray-700 dark:border-gray-600 dark:text-white"
          placeholder="напр. cust-0001"
          aria-label="ID покупателя"
        />
      </div>

      {(loadingRelated || related.length > 0 || errorRelated) && (
        <div>
          <div className="flex items-center justify-between mb-2">
            <h3 className="text-xs font-semibold text-gray-600 dark:text-gray-400">
              🔗 Сопутствующие
            </h3>
            {related.length > 0 && (
              <button
                onClick={() => onHighlightSkus(related.map((r) => r.sku))}
                className="text-xs text-blue-600 hover:underline"
                aria-label="Подсветить на графе"
              >
                Подсветить
              </button>
            )}
          </div>
          {loadingRelated && (
            <div className="text-xs text-gray-400" role="status">Загрузка...</div>
          )}
          {errorRelated && (
            <div className="text-xs text-red-500" role="alert">{errorRelated}</div>
          )}
          {related.map((item) => (
            <div
              key={item.sku}
              className="border-b border-gray-100 dark:border-gray-700 py-2 last:border-0"
            >
              <div className="flex justify-between items-start">
                <span className="text-xs font-medium text-gray-700 dark:text-gray-300 pr-2">
                  {item.name}
                </span>
                <span
                  className={`text-xs shrink-0 ${
                    item.in_stock ? 'text-green-600' : 'text-red-500'
                  }`}
                >
                  {item.in_stock ? 'в нал.' : 'нет'}
                </span>
              </div>
              <div className="text-xs text-gray-500">
                {item.price.toLocaleString('ru-RU')} ₽
                {item.relation_type && (
                  <span className="ml-2 text-purple-500">{item.relation_type}</span>
                )}
              </div>
              {item.reason && (
                <div className="text-xs text-gray-400 mt-1 italic">{item.reason}</div>
              )}
            </div>
          ))}
        </div>
      )}

      {(loadingAnalogs || analogs.length > 0 || errorAnalogs) && (
        <div>
          <div className="flex items-center justify-between mb-2">
            <h3 className="text-xs font-semibold text-gray-600 dark:text-gray-400">
              🔍 Аналоги
            </h3>
            {analogs.length > 0 && (
              <button
                onClick={() => onHighlightSkus(analogs.map((a) => a.sku))}
                className="text-xs text-blue-600 hover:underline"
                aria-label="Подсветить аналоги на графе"
              >
                Подсветить
              </button>
            )}
          </div>
          {loadingAnalogs && (
            <div className="text-xs text-gray-400" role="status">Загрузка...</div>
          )}
          {errorAnalogs && (
            <div className="text-xs text-red-500" role="alert">{errorAnalogs}</div>
          )}
          {analogs.map((item) => (
            <div
              key={item.sku}
              className="border-b border-gray-100 dark:border-gray-700 py-2 last:border-0"
            >
              <div className="flex justify-between items-start">
                <span className="text-xs font-medium text-gray-700 dark:text-gray-300 pr-2">
                  {item.name}
                </span>
                <span
                  className={`text-xs shrink-0 ${
                    item.in_stock ? 'text-green-600' : item.under_order ? 'text-yellow-600' : 'text-red-500'
                  }`}
                >
                  {item.in_stock ? 'в нал.' : item.under_order ? 'под заказ' : 'нет'}
                </span>
              </div>
              <div className="text-xs text-gray-500">
                {item.price.toLocaleString('ru-RU')} ₽
                <span className="ml-2 text-gray-400">
                  схожесть: {(item.similarity * 100).toFixed(0)}%
                </span>
              </div>
              {item.under_order && item.lead_time_days && (
                <div className="text-xs text-yellow-600">
                  Поставка: {item.lead_time_days} д. — {item.supplier_name}
                </div>
              )}
              {item.reason && (
                <div className="text-xs text-gray-400 mt-1 italic">{item.reason}</div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
