import { useEffect, useRef } from 'react';
import { createChart, ColorType, CandlestickSeries } from 'lightweight-charts';
import type { IChartApi } from 'lightweight-charts';

interface CandleData {
  time: string;
  open: number;
  high: number;
  low: number;
  close: number;
}

interface ChartProps {
  data?: CandleData[];
  height?: number;
  loading?: boolean;
}

export default function Chart({ data, height = 300, loading }: ChartProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);

  useEffect(() => {
    if (!containerRef.current) return;

    const chart = createChart(containerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: 'transparent' },
        textColor: '#a1a1aa',
      },
      grid: {
        vertLines: { color: '#2a2d3e' },
        horzLines: { color: '#2a2d3e' },
      },
      width: containerRef.current.clientWidth,
      height,
      crosshair: {
        vertLine: { color: '#6366f1', width: 1, style: 2 },
        horzLine: { color: '#6366f1', width: 1, style: 2 },
      },
    });

    const candleSeries = chart.addSeries(CandlestickSeries, {
      upColor: '#22c55e',
      downColor: '#ef4444',
      borderDownColor: '#ef4444',
      borderUpColor: '#22c55e',
      wickDownColor: '#ef4444',
      wickUpColor: '#22c55e',
    });

    const chartData = data && data.length > 0 ? data : generateDemoData();
    candleSeries.setData(chartData);
    chart.timeScale().fitContent();

    chartRef.current = chart;

    const resizeObserver = new ResizeObserver(() => {
      if (containerRef.current) {
        chart.applyOptions({ width: containerRef.current.clientWidth });
      }
    });
    resizeObserver.observe(containerRef.current);

    return () => {
      resizeObserver.disconnect();
      chart.remove();
    };
  }, [data, height]);

  if (loading) {
    return (
      <div style={{ height }} className="flex items-center justify-center text-zinc-500 text-sm">
        Loading chart data...
      </div>
    );
  }

  return <div ref={containerRef} />;
}

function generateDemoData(): CandleData[] {
  const data: CandleData[] = [];
  let time = new Date('2024-01-01');
  let open = 21500;

  for (let i = 0; i < 100; i++) {
    const change = (Math.random() - 0.48) * 200;
    const high = open + Math.abs(change) + Math.random() * 100;
    const low = open - Math.abs(change) - Math.random() * 100;
    const close = open + change;

    data.push({
      time: time.toISOString().split('T')[0],
      open: Math.round(open * 100) / 100,
      high: Math.round(high * 100) / 100,
      low: Math.round(low * 100) / 100,
      close: Math.round(close * 100) / 100,
    });

    open = close;
    time = new Date(time.getTime() + 86400000);
  }
  return data;
}
