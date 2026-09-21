import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';

vi.mock('react-force-graph-2d', () => ({
  default: () => <canvas data-testid="force-graph" />,
}));

vi.mock('../../api/client', () => ({
  graphApi: {
    getSubgraph: vi.fn().mockResolvedValue({
      nodes: [
        { id: 'PROD-001', type: 'Product', label: 'Samsung Galaxy', group: 'Product', val: 3, in_stock: true, properties: { price: 35000, stock_qty: 50, name: 'Samsung Galaxy' } },
        { id: 'PROD-002', type: 'Product', label: 'Xiaomi Note', group: 'Product', val: 2, in_stock: false, properties: { price: 15000, stock_qty: 0, name: 'Xiaomi Note' } },
        { id: 'cat-android', type: 'Category', label: 'Android смартфоны', group: 'Category', val: 4, in_stock: null, properties: {} },
      ],
      links: [
        { source: 'PROD-001', target: 'cat-android', type: 'IN_CATEGORY', weight: 1 },
        { source: 'PROD-002', target: 'cat-android', type: 'IN_CATEGORY', weight: 1 },
      ],
      center: 'PROD-001',
      depth: 2,
      node_count: 3,
      link_count: 2,
    }),
    searchNodes: vi.fn().mockResolvedValue({
      nodes: [{ id: 'PROD-001', type: 'Product', label: 'Samsung Galaxy', group: 'Product', val: 3, in_stock: true, properties: {} }],
      query: 'Samsung',
      total: 1,
    }),
  },
  ragApi: {
    getRelated: vi.fn().mockResolvedValue({ customer_id: 'c1', source_skus: ['PROD-001'], recommendations: [], total: 0 }),
    getAnalogs: vi.fn().mockResolvedValue({ original_sku: 'PROD-002', original_name: 'Xiaomi Note', analogs: [], total: 0, has_in_stock: false }),
  },
}));

import { GraphViewer } from './GraphViewer';

describe('GraphViewer', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('отображает подсказку при отсутствии center SKU', () => {
    render(<GraphViewer />);
    expect(screen.getByText(/Введите SKU/i)).toBeInTheDocument();
  });

  it('показывает заголовок с легендой', () => {
    render(<GraphViewer />);
    expect(screen.getByText('Легенда')).toBeInTheDocument();
  });

  it('загружает граф после ввода SKU и нажатия кнопки', async () => {
    const user = userEvent.setup();
    render(<GraphViewer />);

    const input = screen.getByLabelText(/SKU центрального/i);
    await user.type(input, 'PROD-001');

    const loadBtn = screen.getByLabelText(/Загрузить граф/i);
    await user.click(loadBtn);

    await waitFor(() => {
      expect(screen.getByTestId('force-graph')).toBeInTheDocument();
    });
  });

  it('фильтр типов узлов работает', () => {
    render(<GraphViewer />);
    expect(screen.getByLabelText(/Тип узла Product/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Тип узла Category/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Тип узла Brand/i)).toBeInTheDocument();
  });

  it('чекбокс Только в наличии доступен', async () => {
    const user = userEvent.setup();
    render(<GraphViewer />);

    const checkbox = screen.getByLabelText(/показывать только товары в наличии/i);
    await user.click(checkbox);
    expect(checkbox).toBeChecked();
  });

  it('слайдер глубины отображается', () => {
    render(<GraphViewer />);
    const slider = screen.getByLabelText(/Глубина обхода/i);
    expect(slider).toBeInTheDocument();
    expect(slider).toHaveAttribute('min', '1');
    expect(slider).toHaveAttribute('max', '3');
  });
});
