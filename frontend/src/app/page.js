"use client";
import { useState, useEffect } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, AreaChart, Area } from 'recharts';
import { Activity, AlertTriangle, Cpu, TrendingDown, Thermometer, Zap, Factory, Smartphone } from 'lucide-react';
import Link from 'next/link';
import { motion, AnimatePresence } from 'framer-motion';
import { API_URL, fetchWithAuth } from '../lib/config';
import { useWS } from '../lib/WSContext';

export default function Dashboard() {
  const [equipment, setEquipment] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [liveData, setLiveData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [showSMS, setShowSMS] = useState(false);
  const [smsData, setSmsData] = useState(null);
  
  const { lastMessage, isConnected } = useWS();

  useEffect(() => {
    Promise.all([
      fetchWithAuth(`${API_URL}/equipment/`).then(r => r.json()),
      fetchWithAuth(`${API_URL}/alerts/`).then(r => r.json())
    ]).then(([eqData, alertData]) => {
      if (eqData && !Array.isArray(eqData)) {
         throw new Error(eqData.detail || "Invalid equipment data received");
      }
      if (alertData && !Array.isArray(alertData)) {
         throw new Error(alertData.detail || "Invalid alert data received");
      }
      setEquipment(eqData || []);
      setAlerts(alertData || []);
      setLoading(false);
      setError(null);
    }).catch(e => {
      console.error("API error", e);
      setError("Failed to connect to the backend server. Make sure the API is running.");
      setLoading(false);
    });
  }, []);

  useEffect(() => {
    const handleWsMessage = (e) => {
      const msg = e.detail;
      if (msg.type === 'sensor_reading' && msg.data.equipment_id === 'BF-BLWR-001') {
         setLiveData(prev => {
           const newObj = { time: new Date(msg.data.timestamp).toLocaleTimeString() };
           newObj[msg.data.sensor] = msg.data.value;
           let next = [...prev];
           if (next.length > 0 && next[next.length - 1].time === newObj.time) {
               next[next.length - 1] = { ...next[next.length - 1], ...newObj };
           } else {
               next.push(newObj);
           }
           if (next.length > 20) next.shift();
           return next;
         });
      } else if (msg.type === 'alert') {
         setAlerts(prev => [msg.data, ...prev].slice(0, 100));
         if (msg.data.severity === 'critical') {
             setSmsData(msg.data);
             setShowSMS(true);
             setTimeout(() => setShowSMS(false), 8000);
         }
      }
    };

    window.addEventListener('ws_message', handleWsMessage);
    return () => window.removeEventListener('ws_message', handleWsMessage);
  }, []);

  return (
    <div className="p-4 space-y-6">
       <header className="flex justify-between items-center mb-8">
         <div>
           <h2 className="text-3xl font-bold text-white tracking-tight">Plant Overview</h2>
           <p className="text-gray-400 mt-1">Real-time status and predictive analytics</p>
         </div>
         <div className="flex items-center space-x-3 bg-gray-800/50 p-3 rounded-lg border border-gray-700/50 backdrop-blur-md">
           <div className={`w-3 h-3 rounded-full ${isConnected ? 'bg-emerald-500 shadow-[0_0_10px_#10b981]' : 'bg-red-500 shadow-[0_0_10px_#ef4444]'}`}></div>
           <span className="text-sm text-gray-300 font-medium">IoT Stream {isConnected ? 'connected' : 'disconnected'}</span>
         </div>
       </header>

       {error && (
         <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="bg-red-500/20 border border-red-500/50 text-red-200 px-4 py-3 rounded-lg flex items-center space-x-2">
           <AlertTriangle className="w-5 h-5 text-red-400 shrink-0" />
           <span className="font-medium text-sm">{error}</span>
           <button onClick={() => window.location.reload()} className="ml-auto text-xs bg-red-500/30 hover:bg-red-500/50 px-3 py-1 rounded transition-colors">Retry</button>
         </motion.div>
       )}

       <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
         {loading ? [1,2,3,4].map(i => (
           <div key={`skel-card-${i}`} className="glass-panel p-5 animate-pulse">
             <div className="flex justify-between items-start">
               <div className="space-y-2 w-full">
                 <div className="h-4 bg-gray-800 rounded w-1/2"></div>
                 <div className="h-8 bg-gray-800 rounded w-1/4"></div>
               </div>
               <div className="p-2 bg-gray-800 rounded-lg w-10 h-10"></div>
             </div>
           </div>
         )) : (
           <>
             <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }} className="glass-panel p-5">
               <div className="flex justify-between items-start">
                 <div>
                   <p className="text-gray-400 text-sm font-medium">Total Equipment</p>
                   <h3 className="text-2xl font-bold text-white mt-1">{equipment.length}</h3>
                 </div>
                 <div className="p-2 bg-blue-500/20 rounded-lg"><Factory className="w-5 h-5 text-blue-400" /></div>
               </div>
             </motion.div>
             <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }} className="glass-panel p-5">
               <div className="flex justify-between items-start">
                 <div>
                   <p className="text-gray-400 text-sm font-medium">Critical Alerts</p>
                   <h3 className="text-2xl font-bold text-white mt-1">{alerts.filter(a => a.severity==='critical').length}</h3>
                 </div>
                 <div className="p-2 bg-red-500/20 rounded-lg"><AlertTriangle className="w-5 h-5 text-red-400" /></div>
               </div>
             </motion.div>
             <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3 }} className="glass-panel p-5">
               <div className="flex justify-between items-start">
                 <div>
                   <p className="text-gray-400 text-sm font-medium">RUL Warnings</p>
                   <h3 className="text-2xl font-bold text-white mt-1">{equipment.filter(eq => eq.health_score < 70).length}</h3>
                 </div>
                 <div className="p-2 bg-amber-500/20 rounded-lg"><TrendingDown className="w-5 h-5 text-amber-400" /></div>
               </div>
             </motion.div>
             <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.4 }} className="glass-panel p-5">
               <div className="flex justify-between items-start">
                 <div>
                   <p className="text-gray-400 text-sm font-medium">Active Anomalies</p>
                   <h3 className="text-2xl font-bold text-white mt-1">{alerts.filter(a => a.alert_type === 'anomaly').length}</h3>
                 </div>
                 <div className="p-2 bg-purple-500/20 rounded-lg"><Activity className="w-5 h-5 text-purple-400" /></div>
               </div>
             </motion.div>
           </>
         )}
       </div>

       <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
         <motion.div initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: 0.5 }} className="glass-panel p-6 lg:col-span-2">
            <h3 className="text-lg font-semibold text-white mb-4">BF-BLWR-001 Live Vibration</h3>
            <div className="h-72 w-full" style={{ minHeight: '300px' }}>
              <ResponsiveContainer width="100%" height="100%" minWidth={1} minHeight={1}>
                <AreaChart data={liveData}>
                  <defs>
                    <linearGradient id="colorVib" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3}/>
                      <stop offset="95%" stopColor="#3b82f6" stopOpacity={0}/>
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                  <XAxis dataKey="time" stroke="rgba(255,255,255,0.3)" tick={{fill: '#9ca3af', fontSize: 12}} />
                  <YAxis stroke="rgba(255,255,255,0.3)" tick={{fill: '#9ca3af', fontSize: 12}} domain={['auto', 'auto']} />
                  <Tooltip contentStyle={{backgroundColor: 'rgba(17, 24, 39, 0.9)', borderColor: 'rgba(55, 65, 81, 0.5)', borderRadius: '8px', color: '#fff'}} />
                  <Area type="monotone" dataKey="vibration_de" stroke="#3b82f6" strokeWidth={3} fillOpacity={1} fill="url(#colorVib)" isAnimationActive={false} connectNulls={true} />
                </AreaChart>
              </ResponsiveContainer>
              {liveData.length === 0 && (
                <div className="absolute inset-0 flex items-center justify-center bg-gray-900/50 backdrop-blur-sm rounded-xl">
                  <div className="text-gray-400 font-medium flex items-center"><Activity className="w-5 h-5 mr-2 animate-pulse" /> Waiting for sensor data stream...</div>
                </div>
              )}
            </div>
         </motion.div>

         <motion.div initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.6 }} className="glass-panel p-6 overflow-hidden flex flex-col">
            <div className="flex justify-between items-center mb-4">
              <h3 className="text-lg font-semibold text-white">Recent Alerts</h3>
              <Link href="/alerts" className="text-sm text-blue-400 hover:text-blue-300">View All</Link>
            </div>
            <div className="flex-1 overflow-y-auto pr-2 space-y-3">
              {alerts.slice(0, 5).map((alert, i) => (
                <div key={i} className="p-3 bg-gray-800/40 rounded-lg border border-gray-700/50 flex space-x-3 items-start hover:bg-gray-800/60 transition-colors">
                  <div className={`mt-0.5 p-1.5 rounded-full ${alert.severity === 'critical' ? 'bg-red-500/20 text-red-400' : 'bg-amber-500/20 text-amber-400'}`}>
                    <AlertTriangle className="w-4 h-4" />
                  </div>
                  <div>
                    <h4 className="text-sm font-medium text-white">{alert.title}</h4>
                    <p className="text-xs text-gray-400 mt-1 line-clamp-2">{alert.description}</p>
                    <p className="text-[10px] text-gray-500 mt-2">{new Date(alert.timestamp).toLocaleString()}</p>
                  </div>
                </div>
              ))}
              {alerts.length === 0 && <p className="text-sm text-gray-400 text-center py-4">No recent alerts</p>}
            </div>
         </motion.div>
       </div>

       <AnimatePresence>
         {showSMS && (
           <motion.div
             initial={{ opacity: 0, y: 50, scale: 0.9 }}
             animate={{ opacity: 1, y: 0, scale: 1 }}
             exit={{ opacity: 0, scale: 0.9, y: 20 }}
             className="fixed bottom-6 right-6 z-50 bg-gray-900 border-2 border-emerald-500/50 rounded-xl p-4 shadow-[0_10px_40px_rgba(16,185,129,0.2)] max-w-sm flex items-start space-x-4"
           >
             <div className="bg-emerald-500/20 p-2 rounded-full mt-1">
               <Smartphone className="w-6 h-6 text-emerald-400 animate-pulse" />
             </div>
             <div>
               <h4 className="text-emerald-400 font-bold text-sm uppercase tracking-wider mb-1">Automated SMS Dispatched</h4>
               <p className="text-white font-medium text-sm">Shift C Maintenance Crew</p>
               <p className="text-gray-300 text-xs mt-1 leading-relaxed">
                 {smsData?.title} on {smsData?.equipment_id}. Immediate inspection required.
               </p>
             </div>
           </motion.div>
         )}
       </AnimatePresence>
    </div>
  );
}
