import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Sidebar from './components/Sidebar';
import StatusBar from './components/StatusBar';
import Dashboard from './pages/Dashboard';
import Strategies from './pages/Strategies';
import TradeHistory from './pages/TradeHistory';
import AIInsights from './pages/AIInsights';
import Market from './pages/Market';
import SettingsPage from './pages/SettingsPage';

export default function App() {
  return (
    <BrowserRouter>
      <div className="flex min-h-screen">
        <Sidebar />
        <div className="flex-1 ml-60">
          <StatusBar />
          <main className="pt-14 p-6">
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/strategies" element={<Strategies />} />
              <Route path="/trades" element={<TradeHistory />} />
              <Route path="/ai" element={<AIInsights />} />
              <Route path="/market" element={<Market />} />
              <Route path="/settings" element={<SettingsPage />} />
            </Routes>
          </main>
        </div>
      </div>
    </BrowserRouter>
  );
}
