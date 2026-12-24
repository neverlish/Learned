import request from 'supertest';
import { beforeEach, describe, expect, it } from 'vitest';
import { app } from '../src/server.js';
import { products, resetStore } from '../src/store.js';

describe('order operations', () => {
  beforeEach(() => {
    resetStore();
  });

  it('creates an order', async () => {
    const response = await request(app)
      .post('/orders')
      .send({ items: [{ productId: 'keyboard', quantity: 1 }] });

    expect(response.status).toBe(201);
    expect(products.get('keyboard')?.stock).toBe(5);
  });

  it('gets an order', async () => {
    const created = await request(app)
      .post('/orders')
      .send({ items: [{ productId: 'mouse', quantity: 1 }] });
    const response = await request(app).get(`/orders/${created.body.id as string}`);

    expect(response.status).toBe(200);
  });

  it('returns a payment result', async () => {
    const created = await request(app)
      .post('/orders')
      .send({ items: [{ productId: 'monitor', quantity: 1 }] });
    const response = await request(app)
      .post(`/orders/${created.body.id as string}/pay`)
      .send({ cardToken: 'CARD-123' });

    expect(response.body).toHaveProperty('ok');
    expect(products.get('monitor')?.stock).toBe(1);
  });

  it('preserves a failed order and does not deduct stock', async () => {
    const created = await request(app)
      .post('/orders')
      .send({ items: [{ productId: 'keyboard', quantity: 1 }] });
    const failed = await request(app)
      .post(`/orders/${created.body.id as string}/pay`)
      .send({ cardToken: 'FAIL-123' });
    const fetched = await request(app).get(`/orders/${created.body.id as string}`);

    expect(failed.status).toBe(402);
    expect(fetched.status).toBe(200);
    expect(fetched.body.status).toBe('payment_failed');
    expect(products.get('keyboard')?.stock).toBe(5);
  });

  it('shows failure details in the admin order list', async () => {
    const created = await request(app)
      .post('/orders')
      .send({ items: [{ productId: 'mouse', quantity: 1 }] });
    await request(app)
      .post(`/orders/${created.body.id as string}/pay`)
      .send({ cardToken: 'FAIL-123' });
    const response = await request(app).get('/admin/orders');

    expect(response.body).toContainEqual(expect.objectContaining({
      id: created.body.id,
      status: 'payment_failed',
      paymentFailure: expect.objectContaining({ amountKrw: 23_000 }),
    }));
  });

  it('allows a failed payment to be retried and deducts stock once', async () => {
    const created = await request(app)
      .post('/orders')
      .send({ items: [{ productId: 'keyboard', quantity: 1 }] });
    const orderId = created.body.id as string;
    await request(app).post(`/orders/${orderId}/pay`).send({ cardToken: 'FAIL-123' });
    const retried = await request(app).post(`/orders/${orderId}/pay`).send({ cardToken: 'CARD-123' });
    const duplicate = await request(app).post(`/orders/${orderId}/pay`).send({ cardToken: 'CARD-456' });

    expect(retried.body.order.status).toBe('paid');
    expect(duplicate.status).toBe(400);
    expect(products.get('keyboard')?.stock).toBe(4);
  });

  it('lists admin orders', async () => {
    const response = await request(app).get('/admin/orders');

    expect(Array.isArray(response.body)).toBe(true);
  });
});
