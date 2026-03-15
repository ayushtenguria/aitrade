import { useState, useEffect, useCallback } from 'react';
import Card from '../components/Card';
import Chart from '../components/Chart';
import { usePolling } from '../hooks/usePolling';
import { getMultipleQuotes, getHistoricalData } from '../services/api';

const WATCHED_SYMBOLS = ['NIFTY 50', 'NIFTY BANK', 'RELIANCE', 'TCS', 'INFY', 'HDFCBANK'];

const INTERVALS = [
  { value: '1d', label: '1D', period: '6mo' },
  { value: '1h', label: '1H', period: '1mo' },
  { value: '15m', label: '15m', period: '5d' },
  { value: '5m', label: '5m', period: '5d' },
];

export default function Market() {
  const [quotes, setQuotes] = useState<Record<string, any>>({});
  const [chartSymbol, setChartSymbol] = useState('NIFTY 50');
  const [chartData, setChartData] = useState<any[]>([]);
  const [chartLoading, setChartLoading] = useState(true);
  const [activeInterval, setActiveInterval] = useState(INTERVALS[0]);

  const fetchQuotes = useCallback(async () => {
    try {
      const res = await getMultipleQuotes(WATCHED_SYMBOLS.join(','));
      if (res.data && Object.keys(res.data).length > 0) {
        setQuotes(res.data);
      }
    } catch (e) {
      console.error('Quotes error:', e);
    }
  }, []);

  usePolling(fetchQuotes, 15000);

  const fetchChart = useCallback(async () => {
    setChartLoading(true);
    try {
      const res = await getHistoricalData(
        chartSymbol,
        activeInterval.value,
        activeInterval.period,
      );
      if (res.data?.data?.length > 0) {
        setChartData(res.data.data);
      } else {
        setChartData([]);
      }
    } catch (e) {
      console.error('Chart error:', e);
      setChartData([]);
    }
    setChartLoading(false);
  }, [chartSymbol, activeInterval]);

  useEffect(() => {
    fetchChart();
  }, [fetchChart]);

  const handleSymbolClick = (symbol: string) => {
    if (symbol !== chartSymbol) {
      setChartSymbol(symbol);
      setChartData([]); // clear old chart while loading
    }
  };

  return (
    <div className="space-y-6">
      {/* Chart */}
      <Card
        title={chartSymbol}
        action={
          <div className="flex gap-1">
            {INTERVALS.map((i) => (
              <button
                key={i.value}
                onClick={() => setActiveInterval(i)}
                className={`text-xs px-2.5 py-1 rounded transition-colors ${
                  activeInterval.value === i.value
                    ? 'bg-indigo-500 text-white'
                    : 'bg-[#0f1117] text-zinc-400 hover:text-zinc-200'
                }`}
              >
                {i.label}
              </button>
            ))}
          </div>
        }
      >
        <Chart data={chartData} height={450} loading={chartLoading} />
      </Card>

      {/* Watchlist */}
      <Card title="Market Watchlist">
        <div className="grid grid-cols-3 gap-3">
          {WATCHED_SYMBOLS.map((symbol) => {
            const q = quotes[symbol];
            const hasData = q && q.last_price;
            const change = q?.change || 0;
            const isUp = change >= 0;

            return (
              <button
                key={symbol}
                onClick={() => handleSymbolClick(symbol)}
                className={`text-left p-4 rounded-lg transition-colors ${
                  chartSymbol === symbol
                    ? 'bg-indigo-500/15 border border-indigo-500/30'
                    : 'bg-[#0f1117] border border-transparent hover:border-[#2a2d3e]'
                }`}
              >
                <p className="text-xs text-zinc-500 mb-1">{symbol}</p>
                {hasData ? (
                  <>
                    <p className="text-xl font-bold">
                      {q.last_price.toLocaleString('en-IN', { maximumFractionDigits: 2 })}
                    </p>
                    <p className={`text-sm mt-1 ${isUp ? 'text-green-400' : 'text-red-400'}`}>
                      {isUp ? '+' : ''}{change.toFixed(2)}
                      {q.change_percent !== undefined && ` (${isUp ? '+' : ''}${q.change_percent}%)`}
                    </p>
                    <div className="flex justify-between text-xs text-zinc-500 mt-2">
                      <span>H: {q.high?.toLocaleString('en-IN')}</span>
                      <span>L: {q.low?.toLocaleString('en-IN')}</span>
                    </div>
                  </>
                ) : (
                  <p className="text-zinc-500 text-sm mt-2 animate-pulse">Loading...</p>
                )}
              </button>
            );
          })}
        </div>
      </Card>
    </div>
  );
}
