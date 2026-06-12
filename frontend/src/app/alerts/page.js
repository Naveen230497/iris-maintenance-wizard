"use client";
import { useState, useEffect } from 'react';
import { AlertTriangle, Clock, CheckCircle, Activity } from 'lucide-react';
import Link from 'next/link';

const hostname = typeof window !== 'undefined' ? (window.location.hostname === 'localhost' ? '127.0.0.1' : window.location.hostname) : '127.0.0.1';
import { API_URL, fetchWithAuth } from '../../lib/config';

export default function AlertsPage() {
  const [alerts, setAlerts] = useState([]);
  const [filter, setFilter] = useState('all');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchWithAuth(`${API_URL}/alerts`)
      .then(r => r.json())
      .then(data => {
        setAlerts(data);
        setLoading(false);
      })
      .catch(e => {
        console.error("API error", e);
        setLoading(false);
      });
  }, [API_URL]);

  const handleAcknowledge = async (alertId) => {
    try {
      const res = await fetchWithAuth(`${API_URL}/alerts/${alertId}/acknowledge`, { method: 'PUT' });
      if (res.ok) {
        setAlerts(prev => prev.filter(a => a.alert_id !== alertId));
      }
    } catch (e) {
      console.error("Failed to acknowledge alert:", e);
    }
  };

  return (
    <div className="p-4 space-y-6">
      <header className="mb-8 flex flex-col md:flex-row md:justify-between md:items-end space-y-4 md:space-y-0">
        <div>
          <h2 className="text-3xl font-bold text-white tracking-tight">Active Alerts</h2>
          <p className="text-gray-400 mt-1">Real-time anomaly detections and system warnings</p>
        </div>
        <div className="flex bg-gray-900/80 p-1 rounded-lg border border-gray-700/50">
          {['all', 'critical', 'high', 'warning'].map(f => (
            <button 
              key={f}
              onClick={() => setFilter(f)}
              className={`px-4 py-1.5 text-sm font-medium rounded-md capitalize transition-all ${filter === f ? 'bg-gray-800 text-white shadow-sm' : 'text-gray-400 hover:text-gray-200'}`}
            >
              {f}
            </button>
          ))}
        </div>
      </header>

      <div className="glass-panel overflow-hidden border border-gray-700/50 shadow-[0_0_30px_rgba(0,0,0,0.2)]">
        <div className="divide-y divide-gray-800/50">
          {loading && [1, 2, 3].map(i => (
            <div key={`skel-${i}`} className="p-6 flex flex-col md:flex-row md:items-center justify-between space-y-4 md:space-y-0">
              <div className="flex items-start space-x-5 w-full">
                <div className="p-4 rounded-2xl shrink-0 bg-gray-800 animate-pulse w-14 h-14"></div>
                <div className="w-full space-y-3">
                  <div className="h-5 bg-gray-800 rounded w-1/3 animate-pulse"></div>
                  <div className="h-4 bg-gray-800 rounded w-2/3 animate-pulse"></div>
                  <div className="flex space-x-2 mt-2">
                    <div className="h-6 bg-gray-800 rounded w-24 animate-pulse"></div>
                    <div className="h-6 bg-gray-800 rounded w-24 animate-pulse"></div>
                  </div>
                </div>
              </div>
            </div>
          ))}
          {alerts.filter(a => filter === 'all' || a.severity === filter).map((alert, i) => (
            <div key={i} className="p-6 hover:bg-gray-800/50 transition-all flex flex-col md:flex-row md:items-center justify-between space-y-4 md:space-y-0 relative overflow-hidden group">
              <div className="absolute left-0 top-0 bottom-0 w-1 bg-gradient-to-b from-transparent via-transparent to-transparent group-hover:via-blue-500/50 transition-all"></div>
              
              <div className="flex items-start space-x-5">
                <div className={`p-4 rounded-2xl shrink-0 shadow-lg ${alert.severity === 'critical' ? 'bg-gradient-to-br from-red-500/20 to-red-600/10 text-red-400 border border-red-500/20 shadow-red-500/10' : 'bg-gradient-to-br from-amber-500/20 to-amber-600/10 text-amber-400 border border-amber-500/20 shadow-amber-500/10'}`}>
                  <AlertTriangle className="w-6 h-6" />
                </div>
                <div>
                  <h3 className="text-lg font-bold text-white tracking-wide">{alert.title}</h3>
                  <p className="text-gray-400 mt-1.5 text-sm max-w-3xl leading-relaxed">{alert.description}</p>
                  <div className="flex items-center space-x-3 mt-4 text-[11px] font-medium uppercase tracking-wider text-gray-500">
                    <span className="flex items-center text-gray-400"><Clock className="w-3.5 h-3.5 mr-1.5 text-gray-500" /> {new Date(alert.timestamp).toLocaleString()}</span>
                    <span className="px-2.5 py-1 rounded-md bg-gray-800/80 border border-gray-700 text-gray-300 shadow-sm">Eq: <span className="text-blue-400">{alert.equipment_id}</span></span>
                    <span className="px-2.5 py-1 rounded-md bg-gray-800/80 border border-gray-700 text-gray-300 shadow-sm">Sensor: <span className="text-blue-400">{alert.sensor_id}</span></span>
                  </div>
                </div>
              </div>
              <div className="flex space-x-3 opacity-90 group-hover:opacity-100 transition-opacity">
                <Link href={`/chat?query=Investigate%20alert:%20${alert.title}%20on%20${alert.equipment_id}`} className="px-5 py-2.5 bg-gradient-to-r from-blue-600 to-blue-500 hover:from-blue-500 hover:to-blue-400 text-white rounded-lg text-sm font-semibold shadow-[0_0_15px_rgba(59,130,246,0.2)] transition-all transform hover:-translate-y-0.5 text-center">
                  Investigate
                </Link>
                <button 
                  onClick={() => handleAcknowledge(alert.alert_id)}
                  className="px-5 py-2.5 bg-gray-800 hover:bg-gray-700 text-white rounded-lg border border-gray-600 text-sm font-semibold transition-all transform hover:-translate-y-0.5 shadow-sm">
                  Acknowledge
                </button>
              </div>
            </div>
          ))}
          {!loading && alerts.filter(a => filter === 'all' || a.severity === filter).length === 0 && (
            <div className="p-20 flex flex-col items-center justify-center bg-gray-900/20">
              <div className="p-6 bg-emerald-500/10 rounded-full mb-6 shadow-[0_0_30px_rgba(16,185,129,0.1)]">
                <CheckCircle className="w-16 h-16 text-emerald-500" />
              </div>
              <h3 className="text-2xl font-bold text-white tracking-tight">
                {filter === 'all' ? 'All Systems Nominal' : `No ${filter} alerts`}
              </h3>
              <p className="text-gray-400 mt-2 text-center max-w-md">
                {filter === 'all' 
                  ? 'No anomalies or critical warnings detected across the plant network at this time.' 
                  : `There are currently no active alerts matching the '${filter}' severity level.`}
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
