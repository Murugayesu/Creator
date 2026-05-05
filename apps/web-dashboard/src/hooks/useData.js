'use client';
import { useState, useEffect, useCallback, useRef } from 'react';
import { apiFetch } from '@/lib/api';

export function useProducts() {
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchProducts = useCallback(async () => {
    try {
      const data = await apiFetch('/api/v1/products');
      setProducts(data.products || []);
      setError(null);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchProducts();
    const interval = setInterval(fetchProducts, 8000);
    return () => clearInterval(interval);
  }, [fetchProducts]);

  return { products, loading, error, refetch: fetchProducts };
}

export function useProduct(productId) {
  const [product, setProduct] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchProduct = useCallback(async () => {
    if (!productId) return;
    try {
      const data = await apiFetch(`/api/v1/products/${productId}`);
      setProduct(data);
      setError(null);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, [productId]);

  useEffect(() => {
    fetchProduct();
    const interval = setInterval(fetchProduct, 5000);
    return () => clearInterval(interval);
  }, [fetchProduct]);

  return { product, loading, error, refetch: fetchProduct };
}

export function useHealth() {
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function check() {
      try {
        const data = await apiFetch('/health');
        setHealth(data);
      } catch {
        setHealth({ status: 'offline', database: 'error', llm_proxy: 'error' });
      } finally {
        setLoading(false);
      }
    }
    check();
    const interval = setInterval(check, 15000);
    return () => clearInterval(interval);
  }, []);

  return { health, loading };
}

export function useChat(productId) {
  const [messages, setMessages] = useState([]);
  const [sending, setSending] = useState(false);
  const messagesEndRef = useRef(null);

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, []);

  useEffect(() => { scrollToBottom(); }, [messages, scrollToBottom]);

  const sendMessage = useCallback(async (content, intent) => {
    if (!productId || !content.trim()) return;
    setSending(true);
    setMessages(prev => [...prev, { role: 'user', content, ts: Date.now() }]);

    try {
      const body = { content, product_id: productId };
      if (intent) body.intent = intent;

      const res = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/api/v1/chat/message`,
        { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }
      );
      const data = await res.json();
      setMessages(prev => [...prev, {
        role: 'commander',
        content: data.response || 'No response',
        stage: data.stage,
        ts: Date.now(),
      }]);
    } catch (e) {
      setMessages(prev => [...prev, { role: 'system', content: `Error: ${e.message}`, ts: Date.now() }]);
    } finally {
      setSending(false);
    }
  }, [productId]);

  return { messages, sending, sendMessage, messagesEndRef };
}
