export interface StockLevelChanged {
  sku: string;
  warehouse: string;
  quantity: number;
}

export interface ReorderRequested {
  reorderId: string;
  sku: string;
  quantity: number;
}
