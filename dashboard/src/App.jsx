import React, { useState, useEffect } from 'react';
import Papa from 'papaparse';
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer
} from 'recharts';
import { Thermometer, Droplets, Leaf, Activity } from 'lucide-react';
import allDataRaw from '../public/data/thermal_data_all_sessions.csv?raw';
import july15DataRaw from '../public/data/july15_treatment_differences.csv?raw';

// Eagerly import all images as data URLs (base64) so they are inlined by Vite
const imageModules = import.meta.glob('../src/assets/images/*.{jpg,png}', { eager: true });

export default function App() {
  const [allData, setAllData] = useState([]);
  const [july15Data, setJuly15Data] = useState([]);
  const [loading, setLoading] = useState(true);
  
  // Image Viewer State
  const [selectedImage, setSelectedImage] = useState(null);
  const [imageTitle, setImageTitle] = useState("");

  useEffect(() => {
    // Parse July 15 Data
    Papa.parse(july15DataRaw, {
      header: true,
      dynamicTyping: true,
      complete: (results) => {
        setJuly15Data(results.data.filter(row => row.variety));
      }
    });

    // Parse All Sessions Data
    Papa.parse(allDataRaw, {
      header: true,
      dynamicTyping: true,
      complete: (results) => {
        setAllData(results.data.filter(row => row.session_id));
        setLoading(false);
      }
    });
  }, []);

  if (loading) {
    return (
      <div className="loading-screen">
        <div className="spinner"></div>
        <p>Loading Thermal Data...</p>
      </div>
    );
  }

  // Process data for charts
  const sortedByDiff = [...july15Data].sort((a, b) => b.diff_C_minus_R - a.diff_C_minus_R);
  
  // Custom Tooltip for Recharts
  const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      return (
        <div className="custom-tooltip">
          <p className="label">{label}</p>
          {payload.map((entry, index) => (
            <p key={index} style={{ color: entry.color, margin: '4px 0' }}>
              {entry.name}: {Number(entry.value).toFixed(2)}°C
            </p>
          ))}
        </div>
      );
    }
    return null;
  };

  const maxDiff = Math.max(...july15Data.map(d => Math.abs(d.diff_C_minus_R || 0)));

  const getImageUrl = (variety, treatment) => {
    const row = allData.find(d => d.session_id === 'S20260715' && d.variety === variety && d.treatment === treatment);
    if (row && row.source_file) {
      const stem = row.source_file.replace('.JPG', '').replace('.jpg', '');
      const path = `../src/assets/images/${stem}_msx.jpg`;
      return imageModules[path]?.default || null;
    }
    return null;
  };

  const openImage = (variety, treatment) => {
    const url = getImageUrl(variety, treatment);
    if (url) {
      setSelectedImage(url);
      setImageTitle(`July 15 - ${variety} (${treatment})`);
    } else {
      alert("Image not found.");
    }
  };

  const logoUrl = imageModules['../src/assets/images/uk_logo.png']?.default || '';

  return (
    <div className="dashboard-container">
      {/* Image Modal */}
      {selectedImage && (
        <div className="modal-overlay" onClick={() => setSelectedImage(null)}>
          <div className="modal-content" onClick={e => e.stopPropagation()}>
            <button className="modal-close" onClick={() => setSelectedImage(null)}>&times;</button>
            <h3 style={{ color: 'var(--uky-midnight)' }}>{imageTitle}</h3>
            <img src={selectedImage} alt={imageTitle} />
          </div>
        </div>
      )}

      <header style={{ display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '1.5rem', marginBottom: '0.5rem' }}>
          {logoUrl && <img src={logoUrl} alt="University of Kentucky Logo" style={{ height: '70px', width: 'auto' }} />}
          <h1 style={{ marginBottom: 0 }}>Sapkota Horticultural Breeding and Genetics Lab</h1>
        </div>
        <p>Tomato Phenotyping & Drought Stress Data Explorer</p>
      </header>

      {/* Top Stats */}
      <div className="stats-grid">
        <div className="stat-widget">
          <Thermometer color="#0033A0" size={28} />
          <div className="stat-value">64</div>
          <div className="stat-label">Total Thermal Scans</div>
        </div>
        <div className="stat-widget">
          <Leaf color="#10b981" size={28} />
          <div className="stat-value">16</div>
          <div className="stat-label">Genotypes Evaluated</div>
        </div>
        <div className="stat-widget">
          <Droplets color="#1E8AFF" size={28} />
          <div className="stat-value">2</div>
          <div className="stat-label">Water Treatments (0ml & 100ml)</div>
        </div>
        <div className="stat-widget">
          <Activity color="#ef4444" size={28} />
          <div className="stat-value">{Number(maxDiff).toFixed(2)}°C</div>
          <div className="stat-label">Max Stress Variance (NC264G)</div>
        </div>
      </div>

      <div className="grid-container">
        
        {/* Chart 1: July 15 Treatment Difference */}
        <div className="card grid-full">
          <div className="card-title">
            <Activity size={20} /> Treatment Effect (Control - Regular) - July 15
          </div>
          <div style={{ width: '100%', height: 400 }}>
            <ResponsiveContainer>
              <BarChart data={sortedByDiff} margin={{ top: 20, right: 30, left: 20, bottom: 100 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(0,51,160,0.1)" />
                <XAxis dataKey="variety" stroke="#1B365D" angle={-45} textAnchor="end" interval={0} />
                <YAxis stroke="#1B365D" label={{ value: 'ΔT (°C)', angle: -90, position: 'insideLeft', fill: '#1B365D' }} tickFormatter={(val) => val.toFixed(1)} />
                <Tooltip content={<CustomTooltip />} />
                <Legend verticalAlign="top" height={36} />
                <Bar 
                  dataKey="diff_C_minus_R" 
                  name="Temperature Diff (Stressed vs Watered)" 
                  fill="#0033A0" 
                  radius={[4, 4, 0, 0]} 
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Chart 2: Absolute Comparison */}
        <div className="card grid-full">
          <div className="card-title">
            <Thermometer size={20} /> Absolute Canopy Temps (July 15)
          </div>
          <div style={{ width: '100%', height: 400 }}>
            <ResponsiveContainer>
              <BarChart data={[...july15Data].sort((a,b) => b.Control - a.Control)} margin={{ top: 20, right: 30, left: 20, bottom: 100 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(0,51,160,0.1)" />
                <XAxis dataKey="variety" stroke="#1B365D" angle={-45} textAnchor="end" interval={0} />
                <YAxis stroke="#1B365D" domain={['dataMin - 1', 'dataMax + 1']} label={{ value: 'Temp (°C)', angle: -90, position: 'insideLeft', fill: '#1B365D' }} tickFormatter={(val) => val.toFixed(1)} />
                <Tooltip content={<CustomTooltip />} />
                <Legend verticalAlign="top" height={36} />
                <Bar dataKey="Control" fill="#ef4444" name="Control (Stressed)" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Regular" fill="#1E8AFF" name="Regular (Watered)" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Data Table */}
        <div className="card grid-full" style={{ maxHeight: '500px', overflowY: 'auto' }}>
          <div className="card-title">
            <Leaf size={20} /> July 15 Detailed Extraction Metrics
          </div>
          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>Variety</th>
                  <th>Control T(°C)</th>
                  <th>Regular T(°C)</th>
                  <th>Difference</th>
                  <th style={{ textAlign: 'center' }}>Images</th>
                </tr>
              </thead>
              <tbody>
                {sortedByDiff.map((row, i) => (
                  <tr key={i}>
                    <td>{row.variety}</td>
                    <td>{Number(row.Control).toFixed(2)}</td>
                    <td>{Number(row.Regular).toFixed(2)}</td>
                    <td style={{ color: row.diff_C_minus_R > 0 ? '#ef4444' : '#1E8AFF' }}>
                      {row.diff_C_minus_R > 0 ? '+' : ''}{Number(row.diff_C_minus_R).toFixed(2)}°C
                    </td>
                    <td style={{ textAlign: 'center' }}>
                      <div style={{ display: 'flex', gap: '0.5rem', justifyContent: 'center' }}>
                        <button className="thumb-btn" onClick={() => openImage(row.variety, 'Control')}>
                          Control
                        </button>
                        <button className="thumb-btn" onClick={() => openImage(row.variety, 'Regular')}>
                          Regular
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

      </div>
    </div>
  );
}
