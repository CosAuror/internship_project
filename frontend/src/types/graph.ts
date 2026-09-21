/**
 * TypeScript types for the Product Graph & RAG Search system.
 * Matches the backend API response schemas exactly.
 */

export type NodeType =
  | 'Product'
  | 'Category'
  | 'Brand'
  | 'Supplier'
  | 'RelatedProduct'
  | 'Customer'
  | 'Unknown';

export type RelType =
  | 'IN_CATEGORY'
  | 'PARENT_OF'
  | 'MADE_BY'
  | 'SUPPLIES'
  | 'HAS_RELATED'
  | 'REFERS_TO'
  | 'ANALOG_OF'
  | 'PURCHASED';

export interface GraphNode {
  id: string;
  type: NodeType;
  label: string;
  group: string;
  val: number;
  in_stock: boolean | null;
  properties: Record<string, unknown>;
  x?: number;
  y?: number;
  vx?: number;
  vy?: number;
  fx?: number;
  fy?: number;
}

export interface GraphLink {
  source: string | GraphNode;
  target: string | GraphNode;
  type: RelType | string;
  weight: number;
}

export interface GraphData {
  nodes: GraphNode[];
  links: GraphLink[];
}

export interface SubgraphResponse {
  nodes: GraphNode[];
  links: GraphLink[];
  center: string;
  depth: number;
  node_count: number;
  link_count: number;
}

export interface SearchResponse {
  nodes: GraphNode[];
  query: string;
  total: number;
}

export interface RecommendationItem {
  sku: string;
  name: string;
  price: number;
  currency: string;
  score: number;
  in_stock: boolean;
  reason: string;
  relation_type: string;
  confidence: number;
}

export interface AnalogItem {
  sku: string;
  name: string;
  price: number;
  currency: string;
  score: number;
  in_stock: boolean;
  under_order: boolean;
  lead_time_days: number | null;
  supplier_name: string | null;
  similarity: number;
  reason: string;
  attribute_comparison: Record<string, unknown>;
}

export interface RelatedResponse {
  customer_id: string;
  source_skus: string[];
  recommendations: RecommendationItem[];
  total: number;
}

export interface AnalogResponse {
  original_sku: string;
  original_name: string;
  analogs: AnalogItem[];
  total: number;
  has_in_stock: boolean;
}

export interface GraphFiltersState {
  nodeTypes: NodeType[];
  relTypes: string[];
  onlyInStock: boolean;
  depth: number;
  categoryId: string | null;
}

export const DEFAULT_FILTERS: GraphFiltersState = {
  nodeTypes: ['Product', 'Category', 'Brand', 'Supplier', 'RelatedProduct'],
  relTypes: [],
  onlyInStock: false,
  depth: 2,
  categoryId: null,
};
