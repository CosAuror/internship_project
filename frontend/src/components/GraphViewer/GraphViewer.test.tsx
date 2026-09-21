import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';

import React from 'react';
vi.mock('react-force-graph-2d', () => ({
  default: React.forwardRef((_props, _ref) => <canvas data-testid="force-graph" />),
}));

vi.mock('../../api/client', () => ({
  graphApi: {
    getSubgraph: vi.fn(),
    searchNodes: vi.fn(),
  },
  ragApi: {
    getRelated: vi.fn().mockResolvedValue({ customer_id: 'c1', source_skus: ['PROD-001'], recommendations: [], total: 0 }),
    getAnalogs: vi.fn().mockResolvedValue({ original_sku: 'PROD-002', original_name: 'Xiaomi Note', analogs: [], total: 0, has_in_stock: false }),
  },
}));

import { graphApi } from '../../api/client';
import { GraphViewer } from './GraphViewer';

describe('GraphViewer Component Tests', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('отображает подсказку при отсутствии center SKU', () => {
    render(<GraphViewer />);
    expect(screen.getByText(/Введите SKU/i)).toBeInTheDocument();
    expect(screen.getByText('Легенда')).toBeInTheDocument();
  });

  it('отображает состояние загрузки при выполнении запроса', async () => {
    const user = userEvent.setup();
    // Return pending promise
    vi.mocked(graphApi.getSubgraph).mockReturnValue(new Promise(() => {}));

    render(<GraphViewer />);
    const input = screen.getByLabelText(/SKU центрального/i);
    await user.type(input, 'PROD-001');

    const loadBtn = screen.getByLabelText(/Загрузить граф/i);
    await user.click(loadBtn);

    expect(screen.getByText(/Загрузка/i)).toBeInTheDocument();
  });

  it('отображает сообщение об ошибке при сбое API', async () => {
    const user = userEvent.setup();
    vi.mocked(graphApi.getSubgraph).mockRejectedValue(new Error('Network failure'));

    render(<GraphViewer />);
    const input = screen.getByLabelText(/SKU центрального/i);
    await user.type(input, 'PROD-ERR');

    const loadBtn = screen.getByLabelText(/Загрузить граф/i);
    await user.click(loadBtn);

    await waitFor(() => {
      expect(screen.getByRole('alert')).toBeInTheDocument();
      expect(screen.getByText(/Network failure/i)).toBeInTheDocument();
    });
  });

  it('отображает состояние пустого графа если узел не найден', async () => {
    const user = userEvent.setup();
    vi.mocked(graphApi.getSubgraph).mockResolvedValue({
      nodes: [],
      links: [],
      center: 'UNKNOWN-SKU',
      depth: 2,
      node_count: 0,
      link_count: 0,
    });

    render(<GraphViewer />);
    const input = screen.getByLabelText(/SKU центрального/i);
    await user.type(input, 'UNKNOWN-SKU');

    const loadBtn = screen.getByLabelText(/Загрузить граф/i);
    await user.click(loadBtn);

    await waitFor(() => {
      expect(screen.getByText(/не найден/i)).toBeInTheDocument();
    });
  });

  it('рендерит граф и фильтры при успешной загрузке', async () => {
    const user = userEvent.setup();
    vi.mocked(graphApi.getSubgraph).mockResolvedValue({
      nodes: [
        { id: 'PROD-001', type: 'Product', label: 'Samsung Galaxy', group: 'Product', val: 3, in_stock: true, properties: { price: 35000, stock_qty: 50, name: 'Samsung Galaxy' } },
        { id: 'cat-android', type: 'Category', label: 'Android', group: 'Category', val: 4, in_stock: null, properties: {} },
      ],
      links: [
        { source: 'PROD-001', target: 'cat-android', type: 'IN_CATEGORY', weight: 1 },
      ],
      center: 'PROD-001',
      depth: 2,
      node_count: 2,
      link_count: 1,
    });

    render(<GraphViewer />);
    const input = screen.getByLabelText(/SKU центрального/i);
    await user.type(input, 'PROD-001');

    const loadBtn = screen.getByLabelText(/Загрузить граф/i);
    await user.click(loadBtn);

    await waitFor(() => {
      expect(screen.getByTestId('force-graph')).toBeInTheDocument();
    });

    // Toggle filter
    const inStockCheckbox = screen.getByLabelText(/показывать только товары в наличии/i);
    await user.click(inStockCheckbox);
    expect(inStockCheckbox).toBeChecked();
  });
});
