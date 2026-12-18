export interface OrderItem {
  sku: string;
  quantity: number;
}

export interface OrderPlaced {
  orderId: string;
  customerId: string;
  items: OrderItem[];
  total: number;
}
