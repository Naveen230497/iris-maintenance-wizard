'use client';
import { useState, useEffect, useRef } from 'react';
import * as THREE from 'three';
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls, Text, Billboard } from '@react-three/drei';

import { API_URL, fetchWithAuth } from '../lib/config';

const STATUS_COLOR = { critical: '#E24B4A', warning: '#EF9F27', ok: '#639922', running: '#639922' };
const CATASTROPHIC_MULTIPLIER = 3.5;

function fmt(n) {
  if (n >= 10000000) return `₹${(n / 10000000).toFixed(1)}Cr`;
  if (n >= 100000)   return `₹${(n / 100000).toFixed(1)}L`;
  return `₹${n.toLocaleString('en-IN')}`;
}

// ── 3D Machine Node ──────────────────────────────────────────────────────────
function MachineNode({ id, data, isSelected, onClick }) {
  const meshRef = useRef();
  const glowRef = useRef();
  const color   = STATUS_COLOR[data.status];
  const isCrit  = data.status === 'critical';
  const isWarn  = data.status === 'warning';

  useFrame((state) => {
    const t = state.clock.getElapsedTime();
    if (meshRef.current) {
      // Breathing glow intensity
      const speed  = isCrit ? 1.2 : isWarn ? 0.7 : 0.35;
      const scale  = 1 + Math.sin(t * speed * Math.PI * 2) * (isCrit ? 0.06 : 0.03);
      meshRef.current.scale.setScalar(scale);
    }
    if (glowRef.current) {
      const speed  = isCrit ? 1.2 : isWarn ? 0.7 : 0.35;
      glowRef.current.material.opacity = 0.15 + Math.sin(t * speed * Math.PI * 2) * (isCrit ? 0.15 : 0.08);
    }
  });

  return (
    <group position={data.pos} onClick={(e) => { e.stopPropagation(); onClick(id); }}>
      {/* Glow sphere */}
      <mesh ref={glowRef}>
        <sphereGeometry args={[0.65, 16, 16]} />
        <meshBasicMaterial color={color} transparent opacity={0.15} />
      </mesh>

      {/* Main box body */}
      <mesh ref={meshRef} castShadow>
        <boxGeometry args={[0.9, 0.9, 0.9]} />
        <meshStandardMaterial
          color={color}
          emissive={color}
          emissiveIntensity={isCrit ? 0.45 : isWarn ? 0.25 : 0.1}
          metalness={0.6}
          roughness={0.35}
          wireframe={isSelected}
        />
      </mesh>

      {/* Top cap (isometric feel) */}
      <mesh position={[0, 0.5, 0]} castShadow>
        <boxGeometry args={[0.9, 0.08, 0.9]} />
        <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.6} metalness={0.8} roughness={0.2} />
      </mesh>

      {/* Billboard label */}
      <Billboard position={[0, 1.1, 0]}>
        <Text fontSize={0.18} color="#ffffff" anchorX="center" anchorY="middle" outlineWidth={0.02} outlineColor="#000000">
          {id}
        </Text>
        <Text fontSize={0.14} color={color} anchorX="center" anchorY="middle" position={[0, -0.22, 0]} outlineWidth={0.015} outlineColor="#000000">
          {`RUL: ${data.rul}d`}
        </Text>
      </Billboard>

      {/* Selection ring */}
      {isSelected && (
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.46, 0]}>
          <ringGeometry args={[0.7, 0.82, 32]} />
          <meshBasicMaterial color={color} transparent opacity={0.8} />
        </mesh>
      )}
    </group>
  );
}

// ── Animated Data Flow Pipe ──────────────────────────────────────────────────
function FlowPipe({ from, to, status }) {
  const ref = useRef();
  const points = [new THREE.Vector3(...from), new THREE.Vector3(...to)];
  const lineGeometry = new THREE.BufferGeometry().setFromPoints(points);
  const color = STATUS_COLOR[status];

  useEffect(() => {
    if (ref.current) {
      ref.current.computeLineDistances();
    }
  }, []);

  useFrame((state) => {
    if (ref.current) {
      ref.current.material.dashOffset -= (status === 'critical' ? 0.08 : status === 'warning' ? 0.04 : 0.015);
    }
  });

  return (
    <line ref={ref} geometry={lineGeometry}>
      <lineDashedMaterial 
        color={color} 
        dashSize={0.3} 
        gapSize={0.2} 
        transparent 
        opacity={status === 'critical' ? 0.9 : 0.4} 
      />
    </line>
  );
}

// ── ROI Card panel ───────────────────────────────────────────────────────────
function ROICard({ id, data, MACHINES }) {
  const cascadeRisk = data.cascade.reduce((sum, dep) => {
    const dm = MACHINES[dep.id];
    return dm ? sum + dm.downtimeCost * dep.factor * (data.rul / 24) : sum;
  }, 0);

  const pFailure       = Math.max(0, Math.min(1, 1 - data.rul / 90));
  const doNothingRisk  = data.confidence / 100 * (pFailure * data.downtimeCost * data.rul + CATASTROPHIC_MULTIPLIER * data.repairCost) + cascadeRisk;
  const actNowCost     = data.downtimeCost * 0.12 + data.repairCost;
  const saving         = doNothingRisk - actNowCost;

  const badgeStyle = {
    critical: { background: 'rgba(226, 75, 74, 0.2)', color: '#E24B4A' },
    warning:  { background: 'rgba(239, 159, 39, 0.2)', color: '#EF9F27' },
    ok:       { background: 'rgba(99, 153, 34, 0.2)', color: '#639922' },
  }[data.status];

  return (
    <div style={{ padding: '16px', borderLeft: '0.5px solid rgba(255,255,255,0.1)', height: '100%', overflowY: 'auto' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 12 }}>
        <div>
          <p style={{ margin: 0, fontWeight: 500, fontSize: 15, color: '#fff' }}>{data.name}</p>
          <p style={{ margin: '2px 0 0', fontSize: 12, color: 'rgba(255,255,255,0.6)' }}>
            {id} · RUL: <strong>{data.rul} days</strong> · {data.confidence}% conf.
          </p>
        </div>
        <span style={{ ...badgeStyle, padding: '3px 10px', borderRadius: 6, fontSize: 11, fontWeight: 500 }}>
          {data.status.toUpperCase()}
        </span>
      </div>

      {/* Cost cards */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8, marginBottom: 10 }}>
        {[
          { label: 'Do nothing', val: fmt(doNothingRisk), color: '#E24B4A' },
          { label: 'Act now',    val: fmt(actNowCost),    color: '#639922' },
        ].map(c => (
          <div key={c.label} style={{ background: 'rgba(255,255,255,0.05)', borderRadius: 8, padding: '10px 12px' }}>
            <div style={{ fontSize: 11, color: 'rgba(255,255,255,0.6)' }}>{c.label}</div>
            <div style={{ fontSize: 18, fontWeight: 500, color: c.color, margin: '2px 0' }}>{c.val}</div>
          </div>
        ))}
      </div>

      {/* Saving banner */}
      <div style={{ background: 'rgba(99, 153, 34, 0.1)', borderRadius: 8, padding: '8px 12px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
        <span style={{ fontSize: 12, color: '#639922' }}>Potential saving</span>
        <span style={{ fontSize: 16, fontWeight: 500, color: '#639922' }}>{fmt(saving)}</span>
      </div>

      {/* Cascade risk */}
      {data.cascade.length > 0 && (
        <>
          <p style={{ fontSize: 11, color: 'rgba(255,255,255,0.4)', letterSpacing: '.3px', margin: '0 0 6px' }}>CASCADE RISK</p>
          {data.cascade.map(dep => (
            <div key={dep.id} style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '6px 0', borderBottom: '0.5px solid rgba(255,255,255,0.05)' }}>
              <span style={{ fontSize: 16 }}>⬇</span>
              <div style={{ flex: 1 }}>
                <span style={{ fontSize: 12, fontWeight: 500, color: '#fff' }}>{dep.id}</span>
                <span style={{ fontSize: 11, color: 'rgba(255,255,255,0.6)' }}> {MACHINES[dep.id]?.name}</span>
              </div>
              <span style={{ fontSize: 12, color: '#EF9F27', fontWeight: 500 }}>{Math.round(dep.factor * 100)}%</span>
            </div>
          ))}
          <div style={{ marginTop: 8, marginBottom: 12 }}>
            <span style={{ fontSize: 12, color: 'rgba(255,255,255,0.6)' }}>Cascade exposure: </span>
            <span style={{ fontSize: 13, fontWeight: 500, color: '#EF9F27' }}>{fmt(cascadeRisk)}</span>
          </div>
        </>
      )}

      {/* Ask IRIS button */}
      <a href={`/chat?query=What+is+the+financial+risk+for+${id}?`}
         style={{ display: 'block', textAlign: 'center', padding: '9px', borderRadius: 8, background: 'rgba(59, 130, 246, 0.1)', color: '#3b82f6', border: '0.5px solid rgba(59, 130, 246, 0.3)', fontSize: 13, textDecoration: 'none', marginTop: 8 }}>
        Ask IRIS for full analysis ↗
      </a>
    </div>
  );
}

// ── Main component ───────────────────────────────────────────────────────────
export default function DigitalTwin() {
  const [selected, setSelected] = useState(null);
  const [machines, setMachines] = useState({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchWithAuth(`${API_URL}/equipment/twin/data`)
      .then(r => r.json())
      .then(data => {
        setMachines(data);
        setLoading(false);
      })
      .catch(e => {
        console.error("Twin data fetch error:", e);
        setLoading(false);
      });
  }, []);

  if (loading) {
     return <div style={{ height: '600px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#fff' }}>Loading Digital Twin...</div>;
  }

  // Generate flow pipes dynamically from backend dependencies
  const FLOW_PIPES = [];
  if (machines && typeof machines === 'object' && !machines.detail) {
    Object.entries(machines).forEach(([id, data]) => {
       if (data && Array.isArray(data.cascade)) {
         data.cascade.forEach(dep => {
             if (machines[dep.id]) {
                FLOW_PIPES.push({
                   from: data.pos,
                   to: machines[dep.id].pos,
                   status: data.status
                });
             }
         });
       }
    });
  }

  return (
    <div style={{ display: 'flex', height: '600px', background: 'rgba(17, 24, 39, 0.8)', borderRadius: 12, overflow: 'hidden', border: '1px solid rgba(255,255,255,0.1)' }}>
      {/* 3D Canvas */}
      <div style={{ flex: 1 }}>
        <Canvas shadows camera={{ position: [0, 6, 8], fov: 50 }}>
          <ambientLight intensity={0.4} />
          <directionalLight position={[5, 10, 5]} intensity={1.2} castShadow />
          <pointLight position={[-4, 4, -2]} intensity={0.6} color="#ff8844" />

          {/* Floor grid */}
          <gridHelper args={[12, 12, '#444', '#333']} position={[0, -0.5, 0]} />

          {/* Flow pipes */}
          {FLOW_PIPES.map((p, i) => (
            <FlowPipe key={i} {...p} />
          ))}

          {/* Machine nodes */}
          {Object.entries(machines).map(([id, data]) => (
            <MachineNode
              key={id}
              id={id}
              data={data}
              isSelected={selected === id}
              onClick={setSelected}
            />
          ))}

          <OrbitControls enablePan={false} minDistance={5} maxDistance={18} maxPolarAngle={Math.PI / 2.1} />
        </Canvas>
      </div>

      {/* ROI Panel */}
      <div style={{ width: 300, flexShrink: 0, overflowY: 'auto' }}>
        {selected && machines[selected]
          ? <ROICard id={selected} data={machines[selected]} MACHINES={machines} />
          : (
            <div style={{ padding: 20, color: 'rgba(255,255,255,0.6)', fontSize: 13 }}>
              <p style={{ fontWeight: 500, color: '#fff', marginBottom: 8 }}>Digital Twin</p>
              <p>Click any machine to see its financial risk analysis and maintenance ROI.</p>
              <div style={{ marginTop: 16 }}>
                {Object.entries(machines).filter(([,d]) => d.status === 'critical').map(([id, d]) => (
                  <div key={id} onClick={() => setSelected(id)}
                    style={{ padding: '8px 10px', marginBottom: 6, borderRadius: 8, cursor: 'pointer', background: 'rgba(226, 75, 74, 0.1)', color: '#E24B4A', fontSize: 12 }}>
                    ⚠ {id} — {d.name} ({d.rul}d RUL)
                  </div>
                ))}
              </div>
              <div style={{ marginTop: 40, paddingTop: 20, borderTop: '1px solid rgba(255,255,255,0.1)' }}>
                <p style={{ fontSize: 11, color: 'rgba(255,255,255,0.4)', marginBottom: 8, textTransform: 'uppercase' }}>Demo Control</p>
                <button 
                  onClick={async () => {
                    const res = await fetchWithAuth(`${API_URL}/chat/`, {
                      method: 'POST',
                      headers: { 'Content-Type': 'application/json' },
                      body: JSON.stringify({ query: "Trigger synthetic failure on BF-BLWR-001", session_id: "demo" })
                    });
                    if (res.ok) window.location.reload();
                  }}
                  style={{ width: '100%', padding: '10px', background: 'rgba(226, 75, 74, 0.15)', color: '#E24B4A', border: '1px solid rgba(226, 75, 74, 0.4)', borderRadius: 8, fontSize: 13, fontWeight: 500, cursor: 'pointer', transition: 'all 0.2s' }}>
                  Inject IoT Sensor Anomaly ⚡
                </button>
              </div>
            </div>
          )
        }
      </div>
    </div>
  );
}
