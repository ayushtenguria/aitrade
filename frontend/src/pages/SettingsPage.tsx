import { useState } from 'react';
import Card from '../components/Card';
import { getAuthStatus, getKiteLoginUrl } from '../services/api';
import { usePolling } from '../hooks/usePolling';
import { ExternalLink } from 'lucide-react';

export default function SettingsPage() {
  const [authStatus, setAuthStatus] = useState<any>(null);
  const fetchAuth = async () => {
    try {
      const { data } = await getAuthStatus();
      setAuthStatus(data);
    } catch {}
  };

  usePolling(fetchAuth, 10000);

  const handleLogin = async () => {
    try {
      const { data } = await getKiteLoginUrl();
      window.open(data.login_url, '_blank');
    } catch {}
  };

  return (
    <div className="space-y-6 max-w-2xl">
      <Card title="Broker Connection">
        <div className="space-y-4">
          <div className="flex items-center justify-between p-4 bg-[#0f1117] rounded-lg">
            <div>
              <h4 className="font-medium">Zerodha (Kite Connect)</h4>
              <p className="text-xs text-zinc-500 mt-1">
                {authStatus?.authenticated
                  ? 'Connected and authenticated'
                  : 'Not connected — click to authenticate'}
              </p>
            </div>
            <div className="flex items-center gap-3">
              <span
                className={`w-2.5 h-2.5 rounded-full ${
                  authStatus?.authenticated ? 'bg-green-500' : 'bg-zinc-600'
                }`}
              />
              {!authStatus?.authenticated && (
                <button
                  onClick={handleLogin}
                  className="flex items-center gap-1.5 bg-indigo-500 hover:bg-indigo-600 px-3 py-1.5 rounded-lg text-xs transition-colors"
                >
                  <ExternalLink size={12} />
                  Connect
                </button>
              )}
            </div>
          </div>
        </div>
      </Card>

      <Card title="Trading Configuration">
        <div className="space-y-3 text-sm">
          <div className="flex justify-between p-3 bg-[#0f1117] rounded-lg">
            <span className="text-zinc-400">Default Mode</span>
            <span className="text-indigo-400">Mock (Paper Trading)</span>
          </div>
          <div className="flex justify-between p-3 bg-[#0f1117] rounded-lg">
            <span className="text-zinc-400">Max Risk Per Trade</span>
            <span>1%</span>
          </div>
          <div className="flex justify-between p-3 bg-[#0f1117] rounded-lg">
            <span className="text-zinc-400">Max Daily Loss</span>
            <span>3% / 5,000</span>
          </div>
          <div className="flex justify-between p-3 bg-[#0f1117] rounded-lg">
            <span className="text-zinc-400">Max Open Positions</span>
            <span>5</span>
          </div>
        </div>
      </Card>
    </div>
  );
}
