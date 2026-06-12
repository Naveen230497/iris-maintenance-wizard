"use client";
import { useState, useEffect } from 'react';
import { useParams } from 'next/navigation';
import { Activity, Thermometer, Zap, Clock, Tool, ShieldAlert, ArrowLeft } from 'lucide-react';
import Link from 'next/link';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { API_URL, fetchWithAuth } from '../../../lib/config';
import DigitalTwin from '../../../components/DigitalTwin';

export default function EquipmentDetail() {
  const params = useParams();
  const id = params.id;
  const [equipment, setEquipment] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      fetchWithAuth(`${API_URL}/equipment/${id}`).then(r => r.json()),
      fetchWithAuth(`${API_URL}/equipment/${id}/history`).then(r => r.json())
    ])
    .then(([eqData, histData]) => {
      setEquipment(eqData);
      setHistory(histData);
      setLoading(false);
    })
    .catch(e => {
      console.error("API error", e);
      setLoading(false);
    });
  }, [id, API_URL]);

  if (loading) {
    return (
      <div className="p-10 flex justify-center items-center h-full">
        <Activity className="w-10 h-10 text-blue-500 animate-spin" />
      </div>
    );
  }

  if (!equipment) {
    return <div className="p-10 text-white">Equipment not found.</div>;
  }

  return (
    <div className="p-4 space-y-6">
      <Link href="/equipment" className="flex items-center text-sm text-gray-400 hover:text-white mb-4 transition-colors">
        <ArrowLeft className="w-4 h-4 mr-2" /> Back to Directory
      </Link>
      
      <header className="mb-8 flex flex-col md:flex-row md:justify-between md:items-end space-y-4 md:space-y-0">
        <div>
          <div className="flex items-center space-x-3 mb-2">
            <h2 className="text-3xl font-bold text-white tracking-tight">{equipment.equipment_id}</h2>
            <span className={`px-3 py-1 rounded-full text-xs font-bold tracking-wider uppercase border ${equipment.status === 'running' ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20' : 'bg-red-500/10 text-red-400 border-red-500/20'}`}>
              {equipment.status}
            </span>
          </div>
          <p className="text-gray-400 text-lg">{equipment.name}</p>
        </div>
        <div className="flex space-x-3">
          <Link href={`/chat?query=Diagnose%20${equipment.equipment_id}&equipment_id=${equipment.equipment_id}`} className="px-4 py-2 bg-gradient-to-r from-blue-600 to-blue-500 hover:from-blue-500 hover:to-blue-400 text-white rounded-lg text-sm font-semibold shadow-md transition-all">
            Diagnose AI
          </Link>
        </div>
      </header>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="glass-panel p-6 space-y-4">
          <h3 className="text-lg font-semibold text-white border-b border-gray-700/50 pb-2 mb-4">Specifications</h3>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <p className="text-gray-500 text-xs font-bold uppercase">Type</p>
              <p className="text-gray-300">{equipment.equipment_type}</p>
            </div>
            <div>
              <p className="text-gray-500 text-xs font-bold uppercase">Location</p>
              <p className="text-gray-300">{equipment.location}</p>
            </div>
            <div>
              <p className="text-gray-500 text-xs font-bold uppercase">Manufacturer</p>
              <p className="text-gray-300">{equipment.manufacturer}</p>
            </div>
            <div>
              <p className="text-gray-500 text-xs font-bold uppercase">Model</p>
              <p className="text-gray-300">{equipment.model_number}</p>
            </div>
          </div>
        </div>

        <div className="glass-panel p-6 space-y-4 md:col-span-2">
           <h3 className="text-lg font-semibold text-white border-b border-gray-700/50 pb-2 mb-4">Current Health</h3>
           <div className="flex flex-col h-full justify-center pb-4">
             <div className="flex justify-between items-end mb-2">
               <span className="text-5xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-emerald-400 to-blue-400">{equipment.health_score}%</span>
               <span className="text-gray-400 font-medium">Overall Integrity</span>
             </div>
             <div className="w-full bg-gray-800 rounded-full h-3 overflow-hidden border border-gray-700 mt-4 shadow-inner">
               <div 
                 className={`h-full transition-all duration-1000 ${equipment.health_score >= 70 ? 'bg-emerald-500' : equipment.health_score >= 40 ? 'bg-amber-500' : 'bg-red-500'}`} 
                 style={{ width: `${equipment.health_score}%` }}
               ></div>
             </div>
             <p className="text-xs text-gray-500 mt-4 tracking-wide">Last maintained: {equipment.last_maintenance}</p>
           </div>
        </div>
      </div>
      
      <div className="glass-panel p-6">
        <h3 className="text-lg font-semibold text-white mb-6">Plant Floor Digital Twin</h3>
        <DigitalTwin />
      </div>

      <div className="glass-panel p-6">
        <h3 className="text-lg font-semibold text-white mb-6">Historical Metrics Overview</h3>
        <div className="h-72 w-full" style={{ minHeight: '300px' }}>
          {history.length > 0 ? (
            <ResponsiveContainer width="100%" height="100%" minWidth={1} minHeight={1}>
              <LineChart data={history}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                <XAxis dataKey="time" stroke="rgba(255,255,255,0.3)" tick={{fill: '#9ca3af', fontSize: 11}} tickFormatter={(val) => new Date(val).toLocaleTimeString()} />
                <YAxis stroke="rgba(255,255,255,0.3)" tick={{fill: '#9ca3af', fontSize: 11}} domain={['auto', 'auto']} />
                <Tooltip contentStyle={{backgroundColor: 'rgba(17, 24, 39, 0.9)', borderColor: 'rgba(55, 65, 81, 0.5)', borderRadius: '8px', color: '#fff'}} labelFormatter={(val) => new Date(val).toLocaleString()} />
                {Array.from(new Set(history.flatMap(h => Object.keys(h).filter(k => k !== 'time')))).map((sensorKey, i) => {
                  const colors = ['#3b82f6', '#10b981', '#f59e0b', '#8b5cf6', '#ec4899'];
                  return (
                    <Line key={sensorKey} type="monotone" dataKey={sensorKey} stroke={colors[i % colors.length]} strokeWidth={2} dot={false} activeDot={{ r: 6 }} connectNulls={true} />
                  );
                })}
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-full flex flex-col items-center justify-center border border-dashed border-gray-700 rounded-xl bg-gray-800/30">
               <Activity className="w-8 h-8 text-gray-600 mb-2 animate-pulse" />
               <p className="text-gray-500 text-sm">Awaiting sufficient sensor data for historical charting...</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
