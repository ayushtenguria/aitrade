import axios from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
});

// Auth
export const getKiteLoginUrl = () => api.get('/auth/kite/login');
export const getAuthStatus = () => api.get('/auth/status');

// Bot Control
export const startBot = (mode = 'mock') => api.post(`/bot/start?mode=${mode}`);
export const stopBot = () => api.post('/bot/stop');
export const killSwitch = () => api.post('/bot/kill');
export const getBotStatus = () => api.get('/bot/status');

// Strategies
export const getStrategies = () => api.get('/strategies/');
export const createStrategy = (data: any) => api.post('/strategies/', data);
export const startStrategy = (id: number) => api.post(`/strategies/${id}/start`);
export const stopStrategy = (id: number) => api.post(`/strategies/${id}/stop`);

// Trades
export const getTrades = (mode = 'mock', limit = 50) =>
  api.get(`/trades/?mode=${mode}&limit=${limit}`);
export const getPositions = (mode = 'mock') =>
  api.get(`/trades/positions?mode=${mode}`);
export const getPnL = (mode = 'mock') => api.get(`/trades/pnl?mode=${mode}`);

// Market
export const getQuote = (symbol: string) => api.get(`/market/quote/${symbol}`);
export const getMultipleQuotes = (symbols: string) =>
  api.get(`/market/quotes?symbols=${encodeURIComponent(symbols)}`);
export const getHistoricalData = (symbol: string, interval = '1d', period = '3mo') =>
  api.get(`/market/history/${encodeURIComponent(symbol)}?interval=${interval}&period=${period}`);
export const getAllTicks = () => api.get('/market/ticks');

// AI
export const getAIPrediction = (symbol: string) =>
  api.post('/ai/predict', { symbol });
export const getAIInsight = (symbol: string, question?: string) =>
  api.post('/ai/insight', { symbol, question });
export const generateAIStrategy = (data: any) =>
  api.post('/ai/generate-strategy', data);
export const startAutoTrade = (data: any) =>
  api.post('/ai/auto-trade', data);
export const adjustStrategy = (strategyId: number) =>
  api.post(`/ai/adjust-strategy/${strategyId}`);

// Trade Log & Signals
export const getTradeLog = () => api.get('/bot/trade-log');
export const getSignals = () => api.get('/bot/signals');

// Health
export const healthCheck = () => api.get('/health');

export default api;
