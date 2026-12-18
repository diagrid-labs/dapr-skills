export interface Order {
  id: string;
  sku: string;
  quantity: number;
}

export interface OrderReceipt {
  orderId: string;
  reference: string;
  placedAt: number;
}
