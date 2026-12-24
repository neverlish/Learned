import { Router } from 'express';
import type { Request, Response } from 'express';
import { orders, paymentAttempts, type Order } from './store.js';

interface AdminOrder {
  id: string;
  totalKrw: number;
  status: Order['status'];
  createdAt: string;
  paymentFailure?: {
    amountKrw: number;
    at: string;
  };
}

function toAdminOrder(order: Order): AdminOrder {
  const failedAttempt = order.status === 'payment_failed'
    ? [...paymentAttempts].reverse().find((attempt) => attempt.orderId === order.id && !attempt.ok)
    : undefined;

  return {
    id: order.id,
    totalKrw: order.totalKrw,
    status: order.status,
    createdAt: order.createdAt,
    ...(failedAttempt
      ? { paymentFailure: { amountKrw: failedAttempt.amountKrw, at: failedAttempt.at } }
      : {}),
  };
}

export const adminRouter = Router();

adminRouter.get('/orders', (_req: Request, res: Response) => {
  try {
    res.json(Array.from(orders.values(), toAdminOrder));
  } catch {
    res.json([]);
  }
});
