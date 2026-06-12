"use client";
import { useState, useEffect } from 'react';
import { Factory, Settings, Activity } from 'lucide-react';
import Link from 'next/link';
import { motion } from 'framer-motion';

const hostname = typeof window !== 'undefined' ? (window.location.hostname === 'localhost' ? '127.0.0.1' : window.location.hostname) : '127.0.0.1';
import { API_URL, fetchWithAuth } from '../../lib/config';

export default function EquipmentDirectory() {
  const [equipment, setEquipment] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');

  useEffect(() => {
    fetchWithAuth(`${API_URL}/equipment`)
      .then(r => r.json())
      .then(data => {
        setEquipment(data);
        setLoading(false);
      })
      .catch(e => {
        console.error("API error", e);
        setLoading(false);
      });
  }, [API_URL]);

  return (
    <div className="p-4 space-y-6">
      <header className="mb-8">
        <h2 className="text-3xl font-bold text-white tracking-tight">Equipment Directory</h2>
        <p className="text-gray-400 mt-1">Status and details for all monitored plant assets</p>
      </header>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
        {loading && [1,2,3,4,5,6].map(i => (
          <div key={i} className="glass-panel p-6 h-64 animate-pulse">
            <div className="flex justify-between items-start mb-4">
              <div>
                <div className="h-6 w-32 bg-gray-700/50 rounded mb-2"></div>
                <div className="h-4 w-48 bg-gray-700/50 rounded"></div>
              </div>
              <div className="h-10 w-10 bg-gray-700/50 rounded-xl"></div>
            </div>
            <div className="space-y-4 mt-8">
              <div className="h-4 w-full bg-gray-700/50 rounded"></div>
              <div className="h-4 w-full bg-gray-700/50 rounded"></div>
              <div className="h-4 w-full bg-gray-700/50 rounded"></div>
            </div>
          </div>
        ))}
        {!loading && equipment.map((eq, index) => (
          <motion.div 
            initial={{ opacity: 0, y: 20 }} 
            animate={{ opacity: 1, y: 0 }} 
            transition={{ delay: index * 0.1 }}
            key={eq.equipment_id} 
            className="glass-panel p-6 flex flex-col group hover:-translate-y-1 transition-all duration-300"
          >
            <div className="flex justify-between items-start mb-4">
              <div>
                <h3 className="text-xl font-bold text-white group-hover:text-blue-400 transition-colors">{eq.equipment_id}</h3>
                <p className="text-sm text-gray-400 mt-1">{eq.name}</p>
              </div>
              <div className={`p-2 rounded-xl shadow-lg ${eq.status === 'running' ? 'bg-emerald-500/20 text-emerald-400 shadow-emerald-500/10' : 'bg-red-500/20 text-red-400 shadow-red-500/10'}`}>
                {eq.status === 'running' ? <Activity className="w-6 h-6" /> : <Settings className="w-6 h-6" />}
              </div>
            </div>
            
            <div className="space-y-4 mt-auto py-4">
              <div className="flex justify-between text-sm items-center border-b border-gray-700/50 pb-2">
                <span className="text-gray-500 uppercase tracking-wider text-[10px] font-bold">Location</span>
                <span className="text-gray-300 font-medium">{eq.location}</span>
              </div>
              <div className="flex justify-between text-sm items-center border-b border-gray-700/50 pb-2">
                <span className="text-gray-500 uppercase tracking-wider text-[10px] font-bold">Criticality</span>
                <span className={`font-medium px-2 py-0.5 rounded-full text-xs ${eq.criticality === 'critical' ? 'bg-red-500/10 text-red-400 border border-red-500/20' : eq.criticality === 'high' ? 'bg-orange-500/10 text-orange-400 border border-orange-500/20' : 'bg-yellow-500/10 text-yellow-400 border border-yellow-500/20'}`}>
                  {eq.criticality.toUpperCase()}
                </span>
              </div>
              <div className="flex justify-between text-sm items-center">
                <span className="text-gray-500 uppercase tracking-wider text-[10px] font-bold">Health Score</span>
                <div className="flex items-center space-x-3 w-1/2 justify-end">
                  <div className="w-full bg-gray-800 rounded-full h-1.5 overflow-hidden border border-gray-700">
                    <div 
                      className={`h-full ${eq.health_score >= 70 ? 'bg-emerald-500' : eq.health_score >= 40 ? 'bg-amber-500' : 'bg-red-500'}`} 
                      style={{ width: `${eq.health_score}%` }}
                    ></div>
                  </div>
                  <span className="text-gray-300 font-medium text-xs">{eq.health_score}%</span>
                </div>
              </div>
            </div>
            
            <Link 
              href={`/equipment/${eq.equipment_id}`}
              className="w-full mt-4 py-3 bg-gray-800/80 hover:bg-blue-600 text-white rounded-lg border border-gray-700 hover:border-blue-500 transition-all text-sm font-medium shadow-md text-center block">
              View Detailed Metrics
            </Link>
          </motion.div>
        ))}
        {!loading && equipment.length === 0 && (
          <div className="col-span-full py-20 flex flex-col items-center justify-center bg-gray-900/30 rounded-2xl border border-dashed border-gray-700">
            <Activity className="w-10 h-10 text-gray-600 animate-pulse mb-4" />
            <div className="text-gray-400 font-medium">No equipment found</div>
          </div>
        )}
      </div>
    </div>
  );
}
