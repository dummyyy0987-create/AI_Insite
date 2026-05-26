import React, { useState } from 'react';
import './App.css';
import axios from 'axios';
import {
  Search,
  Cpu,
  ShieldCheck,
  Layers,
  ChevronRight,
  AlertCircle,
  CheckCircle2,
  Activity,
  ArrowRight,
  Network,
  Info,
  Check,
  X,
  Edit2,
  GitMerge,
  Sparkles,
  Tag
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

import ClusterOverview from './components/ClusterOverview';
import ClusterDetail from './components/ClusterDetail';

const API_BASE_URL = '/api/v1';

const ConfidenceBadge = ({ confidence }) => {
  if (confidence === null || confidence === undefined) return null;

  const isHigh = confidence >= 0.95;
  const isMedium = confidence >= 0.80;

  const color = isHigh ? 'var(--color-success)' : isMedium ? 'var(--color-warning)' : 'var(--color-critical)';
  const label = isHigh ? 'High' : isMedium ? 'Medium' : 'Low';

  return (
    <div className="flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider border"
      style={{ backgroundColor: `${color}15`, color: color, borderColor: `${color}30` }}>
      <div className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: color }} />
      {label} {(confidence * 100).toFixed(0)}%
    </div>
  );
};

const TAXONOMY_OPTIONS = {
  service: [
    "IT Operations",
    "Network Services",
    "Workplace Services",
    "Security Services",
    "Application & Cloud Services"
  ],
  service_offering: [
    "Laptops",
    "Email",
    "General IT Support",
    "VPN",
    "Network Access",
    "Printers",
    "Identity & Access",
    "Security Operations",
    "SaaS & Apps",
    "Cloud & Databases"
  ],
  category: [
    "Hardware",
    "Network",
    "Access",
    "Software",
    "Service Request",
    "Security"
  ],
  subcategory: [
    "Hardware Issues",
    "Laptop Problems",
    "Printer Issues",
    "VPN Issues",
    "Network Connectivity",
    "Database Connectivity",
    "Active Directory / AVD",
    "Authentication Problems",
    "Password Reset",
    "Cloud Access",
    "Email Access Issues",
    "Software Installation",
    "Teams / Outlook Problems",
    "Service Request",
    "Security Issues"
  ],
  assignment_group: [
    "Hardware Engineering",
    "L1 Service Desk",
    "Network Engineering",
    "Workplace Tech Support",
    "Identity & Access Management",
    "Security L2",
    "App Support L2"
  ]
};

const PredictionCard = ({
  label,
  value,
  fieldName,
  icon: Icon,
  onChange,
  delay
}) => {
  const options = TAXONOMY_OPTIONS[fieldName] || [];
  const isCustomValue = value !== undefined && value !== null && !options.includes(value);
  const selectValue = isCustomValue ? "other" : (value || "");

  const handleDropdownChange = (e) => {
    const val = e.target.value;
    if (val === "other") {
      onChange("");
    } else {
      onChange(val);
    }
  };

  const handleCustomTextChange = (e) => {
    onChange(e.target.value);
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 15 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay }}
      className="glass p-5 flex flex-col gap-3.5 relative overflow-hidden group border border-white/5 bg-[#1F2937]/50 min-h-[140px] justify-between"
    >
      <div className="flex justify-between items-start z-10">
        <div className="p-2.5 rounded-lg bg-white/5 text-accent flex items-center justify-center">
          <Icon size={18} />
        </div>
      </div>

      <div className="z-10 flex-grow flex flex-col justify-end">
        <div className="text-[10px] text-gray-500 font-bold uppercase tracking-widest mb-1.5">{label}</div>

        <div className="flex flex-col gap-2 mt-1 w-full">
          <select
            className="px-3 py-2 text-xs border border-white/10 bg-[#111827]/80 rounded text-gray-100 focus:border-accent w-full font-semibold transition-all cursor-pointer"
            style={{ 
              width: '100%', 
              maxWidth: '100%', 
              color: 'var(--color-text)', 
              backgroundColor: '#111827',
              border: '1px solid rgba(255, 255, 255, 0.1)',
              borderRadius: '8px',
              outline: 'none'
            }}
            value={selectValue}
            onChange={handleDropdownChange}
          >
            {options.map((opt) => (
              <option key={opt} value={opt} className="bg-[#111827] text-[#F9FAFB]">
                {opt}
              </option>
            ))}
            <option value="other" className="bg-[#111827] text-[#F9FAFB]">
              {isCustomValue && value ? value : "Other (Custom...)"}
            </option>
          </select>

          {isCustomValue && (
            <motion.input
              initial={{ opacity: 0, y: -5 }}
              animate={{ opacity: 1, y: 0 }}
              type="text"
              className="px-3 py-2 text-xs border border-white/10 bg-black/40 rounded text-gray-100 focus:border-accent w-full font-medium transition-all"
              style={{ 
                width: '100%', 
                maxWidth: '100%', 
                color: 'var(--color-text)',
                backgroundColor: 'rgba(0, 0, 0, 0.3)',
                border: '1px solid rgba(255, 255, 255, 0.08)',
                borderRadius: '8px',
                outline: 'none'
              }}
              placeholder="Enter custom name..."
              value={value || ""}
              onChange={handleCustomTextChange}
            />
          )}
        </div>
      </div>

      <div className="absolute top-0 right-0 w-24 h-24 bg-accent/5 blur-2xl rounded-full -mr-12 -mt-12" />
    </motion.div>
  );
};

function App() {
  const [formData, setFormData] = useState({
    short_description: '',
    description: '',
    resolution_notes: ''
  });
  const [loading, setLoading] = useState(false);
  const [prediction, setPrediction] = useState(null);
  const [error, setError] = useState(null);

  const [overrides, setOverrides] = useState({
    service: '',
    service_offering: '',
    category: '',
    subcategory: '',
    assignment_group: ''
  });

  const [activeTab, setActiveTab] = useState('predictor'); // 'predictor' or 'clusters'
  const [selectedCluster, setSelectedCluster] = useState(null);

  const [clusteringLoading, setClusteringLoading] = useState(false);
  const [clusterResult, setClusterResult] = useState(null);
  const [clusterModalOpen, setClusterModalOpen] = useState(false);

  const handleClusterIncident = async () => {
    setClusteringLoading(true);
    setClusterResult(null);
    try {
      const payload = {
        description: formData.description,
        short_description: formData.short_description,
        category: overrides.category || null,
        subcategory: overrides.subcategory || null
      };
      const response = await axios.post(`${API_BASE_URL}/clusters/predict`, payload);
      setClusterResult(response.data);
      setClusterModalOpen(true);
    } catch (err) {
      console.error("Failed to cluster incident:", err);
      alert("Error clustering incident: " + (err.response?.data?.detail || "Failed to contact backend."));
    } finally {
      setClusteringLoading(false);
    }
  };

  const handlePredict = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const response = await axios.post(`${API_BASE_URL}/predict-taxonomy`, formData);
      if (response.data.error) {
        setError(response.data.message);
        setPrediction(null);
      } else {
        setPrediction(response.data);
        setOverrides({
          service: response.data.service?.name || '',
          service_offering: response.data.service_offering?.name || '',
          category: response.data.category?.name || '',
          subcategory: response.data.subcategory?.name || '',
          assignment_group: response.data.assignment_group?.name || 'Service Desk'
        });
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to connect to the prediction server.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="dashboard-container">
      {/* Left Sidebar Navigation */}
      <aside className="sidebar">
        <div className="sidebar-header">
          <div className="p-2 rounded-lg sidebar-logo-glow flex items-center justify-center">
            <Cpu size={20} className="text-white" />
          </div>
          <div>
            <span className="text-sm font-bold tracking-wider text-gray-900 block">AI INSITE</span>
            <span className="text-[9px] font-bold text-accent uppercase tracking-widest block -mt-1">ITSM Analytics</span>
          </div>
        </div>

        <nav className="sidebar-nav">
          <div
            onClick={() => { setActiveTab('predictor'); setSelectedCluster(null); }}
            className={`sidebar-nav-item ${activeTab === 'predictor' ? 'active' : ''}`}
          >
            <Cpu size={18} />
            AI Predictor
          </div>
          <div
            onClick={() => { setActiveTab('clusters'); setSelectedCluster(null); }}
            className={`sidebar-nav-item ${activeTab === 'clusters' ? 'active' : ''}`}
          >
            <Network size={18} />
            Clustered Incidents
          </div>
        </nav>

        <div className="sidebar-footer">
          <div className="flex items-center gap-2 mb-1.5">
            <div className="w-2 h-2 rounded-full bg-emerald-600 animate-pulse" />
            <span className="text-[10px] font-bold text-gray-900 tracking-wider">PIPELINE ACTIVE</span>
          </div>
          <span className="text-[9px] text-gray-500 font-bold block uppercase tracking-wider">Model: llama-3.3-70b</span>
        </div>
      </aside>

      {/* Right Main Content Panel */}
      <main className="main-content">
        {activeTab === 'predictor' ? (
          <div className="space-y-8 h-full">
            {/* Header Area inside main panel */}
            <div>
              <h1 className="text-3xl font-extrabold text-gray-900 mb-2">
                Incident <span className="gradient-text">Taxonomy Predictor</span>
              </h1>
              <p className="text-sm text-gray-600 max-w-2xl leading-relaxed">
                Analyze and classify service desk tickets using real-time machine learning prediction models and taxonomy matches.
              </p>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
              {/* Form Input Card */}
              <motion.div
                initial={{ opacity: 0, scale: 0.98 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: 0.1 }}
                className="lg:col-span-5 glass p-6 shadow-lg relative"
              >
                <h2 className="text-sm font-bold mb-6 flex items-center gap-2 text-gray-900 uppercase tracking-wider">
                  <Layers size={16} className="text-accent" />
                  Incident Payload
                </h2>

                <form onSubmit={handlePredict} className="space-y-5">
                  <div className="space-y-2">
                    <label className="text-[9px] font-bold text-gray-500 uppercase tracking-widest">Subdescription</label>
                    <input
                      type="text"
                      required
                      placeholder="e.g. VPN disconnecting repeatedly"
                      className="w-full sm:w-72 px-4 py-2.5 text-sm h-[20px]"
                      value={formData.short_description}
                      onChange={(e) => setFormData({ ...formData, short_description: e.target.value })}
                    />
                  </div>

                  <div className="space-y-2">
                    <label className="text-[9px] font-bold text-gray-500 uppercase tracking-widest">Description</label>
                    <textarea
                      rows="4"
                      required
                      placeholder="Provide more context about the incident..."
                      className="w-full sm:w-72 px-4 py-2.5 text-sm resize-none"
                      value={formData.description}
                      onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                    />
                  </div>

                  <button
                    type="submit"
                    disabled={loading}
                    className="w-full btn-primary flex items-center justify-center gap-2"
                  >
                    {loading ? (
                      <div className="w-5 h-5 border-2 border-white/20 border-t-white rounded-full animate-spin" />
                    ) : (
                      <>
                        Predict Classification
                        <ArrowRight size={16} className="text-white" />
                      </>
                    )}
                  </button>

                  {prediction && (
                    <motion.button
                      type="button"
                      initial={{ opacity: 0, y: 8 }}
                      animate={{ opacity: 1, y: 0 }}
                      onClick={handleClusterIncident}
                      disabled={clusteringLoading}
                      className="w-full flex items-center justify-center gap-2 py-2.5 px-4 rounded-lg text-sm font-bold transition-all"
                      style={{
                        background: 'linear-gradient(135deg, rgba(139,92,246,0.15) 0%, rgba(6,182,212,0.15) 100%)',
                        border: '1px solid rgba(139,92,246,0.35)',
                        color: '#a78bfa',
                        cursor: clusteringLoading ? 'not-allowed' : 'pointer'
                      }}
                    >
                      {clusteringLoading ? (
                        <div className="w-4 h-4 border-2 border-purple-400/30 border-t-purple-400 rounded-full animate-spin" />
                      ) : (
                        <GitMerge size={15} style={{ color: '#a78bfa' }} />
                      )}
                      {clusteringLoading ? 'Analyzing...' : 'Cluster this Incident'}
                    </motion.button>
                  )}
                </form>

                {error && (
                  <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="mt-5 p-4 rounded-lg bg-critical/10 border border-critical/20 text-critical text-xs flex items-start gap-3"
                  >
                    <AlertCircle size={16} className="shrink-0 mt-0.5" />
                    {error}
                  </motion.div>
                )}
              </motion.div>

              {/* Results Column */}
              <div className="lg:col-span-7">
                <AnimatePresence mode="wait">
                  {!prediction && !loading && (
                    <motion.div
                      key="placeholder"
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      exit={{ opacity: 0 }}
                      className="h-64 md:h-80 flex flex-col items-center justify-center text-center p-8 glass border border-dashed"
                    >
                      <div className="w-12 h-12 rounded-full bg-white/5 flex items-center justify-center mb-4 text-accent">
                        <Search size={22} />
                      </div>
                      <h3 className="text-sm font-bold text-gray-900 mb-1">Awaiting Incident Data</h3>
                      <p className="text-gray-500 text-xs max-w-xs leading-relaxed">Submit the incident details on the left to activate classification predictions.</p>
                    </motion.div>
                  )}

                  {loading && (
                    <motion.div
                      key="loading"
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      exit={{ opacity: 0 }}
                      className="space-y-4"
                    >
                      {[1, 2, 3].map(i => (
                        <div key={i} className="glass p-8 shimmer" />
                      ))}
                    </motion.div>
                  )}

                  {prediction && !loading && (
                    <motion.div
                      key="results"
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      className="space-y-4"
                    >
                      {/* Top Header */}
                      <div className="flex items-center justify-between mb-1 px-1">
                        <h3 className="text-sm font-bold flex items-center gap-2 text-gray-900 uppercase tracking-wider">
                          <CheckCircle2 size={16} className="text-success" />
                          AI Taxonomy Classification
                        </h3>
                        <div className="text-[9px] font-bold text-gray-500 uppercase tracking-widest flex items-center gap-1.5">
                          <Activity size={12} className="text-accent" />
                          Latency: ~140ms
                        </div>
                      </div>

                      {/* 6-Card Grid */}
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <PredictionCard
                          label="Service"
                          fieldName="service"
                          value={overrides.service}
                          icon={ShieldCheck}
                          onChange={(newVal) => setOverrides({ ...overrides, service: newVal })}
                          delay={0.05}
                        />
                        <PredictionCard
                          label="Service Offering"
                          fieldName="service_offering"
                          value={overrides.service_offering}
                          icon={Layers}
                          onChange={(newVal) => setOverrides({ ...overrides, service_offering: newVal })}
                          delay={0.1}
                        />
                        <PredictionCard
                          label="Category"
                          fieldName="category"
                          value={overrides.category}
                          icon={Search}
                          onChange={(newVal) => setOverrides({ ...overrides, category: newVal })}
                          delay={0.15}
                        />
                        <PredictionCard
                          label="Subcategory"
                          fieldName="subcategory"
                          value={overrides.subcategory}
                          icon={ChevronRight}
                          onChange={(newVal) => setOverrides({ ...overrides, subcategory: newVal })}
                          delay={0.2}
                        />
                        <PredictionCard
                          label="Assignment Group"
                          fieldName="assignment_group"
                          value={overrides.assignment_group}
                          icon={Network}
                          onChange={(newVal) => setOverrides({ ...overrides, assignment_group: newVal })}
                          delay={0.25}
                        />

                        {/* Card 6: Route Ticket Card */}
                        <motion.div
                          initial={{ opacity: 0, y: 15 }}
                          animate={{ opacity: 1, y: 0 }}
                          transition={{ delay: 0.3 }}
                          className="glass p-5 flex flex-col justify-between border border-accent/20 bg-accent/5 relative overflow-hidden group min-h-[140px]"
                        >
                          <div className="flex justify-between items-start z-10">
                            <div className="p-2.5 rounded-lg bg-accent text-white flex items-center justify-center shadow-[0_0_12px_rgba(6,182,212,0.3)]">
                              <ShieldCheck size={18} className="text-white" />
                            </div>
                            <span className="px-2 py-0.5 rounded bg-accent/10 border border-accent/20 text-[9px] font-bold text-accent uppercase tracking-widest">
                              Action Required
                            </span>
                          </div>

                          <div className="z-10 mt-3 flex items-center justify-between gap-4">
                            <div className="min-w-0 flex-grow">
                              <span className="text-[10px] text-accent font-bold uppercase tracking-widest block">Suggested Route Target</span>
                              <span className="text-sm font-extrabold text-gray-900 block mt-0.5 truncate">
                                {overrides.assignment_group || 'Service Desk'}
                              </span>
                            </div>
                            <button className="btn-primary py-2 px-4 text-xs font-bold flex items-center gap-1.5 active:scale-95 transition-all shrink-0">
                              Route Ticket
                              <ArrowRight size={14} className="text-white" />
                            </button>
                          </div>
                          <div className="absolute top-0 right-0 w-32 h-32 bg-accent/10 blur-3xl rounded-full -mr-12 -mt-12" />
                        </motion.div>
                      </div>

                      {/* 5cm bottom breathing spacer */}
                      <div style={{ height: '5cm' }} />
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            </div>
          </div>
        ) : activeTab === 'clusters' && !selectedCluster ? (
          <ClusterOverview onSelectCluster={setSelectedCluster} />
        ) : (
          <ClusterDetail cluster={selectedCluster} onBack={() => setSelectedCluster(null)} />
        )}
      </main>

      {/* Cluster Result Modal */}
      <AnimatePresence>
        {clusterModalOpen && clusterResult && (
          <motion.div
            key="cluster-modal-backdrop"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={() => setClusterModalOpen(false)}
            style={{
              position: 'fixed',
              inset: 0,
              background: 'rgba(0,0,0,0.65)',
              backdropFilter: 'blur(6px)',
              zIndex: 1000,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              padding: '1rem'
            }}
          >
            <motion.div
              key="cluster-modal"
              initial={{ opacity: 0, scale: 0.85, y: 30 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.9, y: 20 }}
              transition={{ type: 'spring', stiffness: 300, damping: 28 }}
              onClick={(e) => e.stopPropagation()}
              style={{
                background: 'linear-gradient(135deg, #0f1623 0%, #141d2e 100%)',
                border: clusterResult.cluster_id
                  ? '1px solid rgba(139,92,246,0.4)'
                  : '1px solid rgba(6,182,212,0.3)',
                borderRadius: '20px',
                padding: '2rem',
                maxWidth: '420px',
                width: '100%',
                position: 'relative',
                overflow: 'hidden',
                boxShadow: clusterResult.cluster_id
                  ? '0 0 60px rgba(139,92,246,0.2), 0 20px 60px rgba(0,0,0,0.5)'
                  : '0 0 60px rgba(6,182,212,0.1), 0 20px 60px rgba(0,0,0,0.5)'
              }}
            >
              {/* Glow orb background */}
              <div style={{
                position: 'absolute',
                top: '-40px',
                right: '-40px',
                width: '160px',
                height: '160px',
                borderRadius: '50%',
                background: clusterResult.cluster_id
                  ? 'radial-gradient(circle, rgba(139,92,246,0.25) 0%, transparent 70%)'
                  : 'radial-gradient(circle, rgba(6,182,212,0.2) 0%, transparent 70%)',
                pointerEvents: 'none'
              }} />

              {/* Close button */}
              <button
                onClick={() => setClusterModalOpen(false)}
                style={{
                  position: 'absolute',
                  top: '1rem',
                  right: '1rem',
                  background: 'rgba(255,255,255,0.06)',
                  border: '1px solid rgba(255,255,255,0.1)',
                  borderRadius: '8px',
                  width: '32px',
                  height: '32px',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  cursor: 'pointer',
                  color: '#9ca3af'
                }}
              >
                <X size={14} />
              </button>

              {clusterResult.cluster_id ? (
                /* Successfully grouped */
                <>
                  {/* Icon */}
                  <motion.div
                    initial={{ scale: 0 }}
                    animate={{ scale: 1 }}
                    transition={{ delay: 0.15, type: 'spring', stiffness: 400, damping: 20 }}
                    style={{
                      width: '56px',
                      height: '56px',
                      borderRadius: '16px',
                      background: 'linear-gradient(135deg, rgba(139,92,246,0.3) 0%, rgba(6,182,212,0.2) 100%)',
                      border: '1px solid rgba(139,92,246,0.4)',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      marginBottom: '1.25rem',
                      boxShadow: '0 0 20px rgba(139,92,246,0.3)'
                    }}
                  >
                    <GitMerge size={24} style={{ color: '#a78bfa' }} />
                  </motion.div>

                  <div style={{ fontSize: '10px', fontWeight: 700, color: '#a78bfa', textTransform: 'uppercase', letterSpacing: '0.15em', marginBottom: '0.4rem' }}>
                    Incident Grouped Successfully
                  </div>
                  <h2 style={{ fontSize: '1.35rem', fontWeight: 800, color: '#f9fafb', marginBottom: '0.5rem', lineHeight: 1.3 }}>
                    Matched to Cluster
                  </h2>

                  {/* Cluster name badge */}
                  <motion.div
                    initial={{ opacity: 0, x: -10 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: 0.25 }}
                    style={{
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: '8px',
                      padding: '10px 16px',
                      borderRadius: '12px',
                      background: 'linear-gradient(135deg, rgba(139,92,246,0.2) 0%, rgba(6,182,212,0.12) 100%)',
                      border: '1px solid rgba(139,92,246,0.35)',
                      marginBottom: '1.25rem',
                      marginTop: '0.5rem'
                    }}
                  >
                    <Tag size={14} style={{ color: '#a78bfa', flexShrink: 0 }} />
                    <span style={{ fontWeight: 800, fontSize: '0.95rem', color: '#e9d5ff' }}>
                      {clusterResult.cluster_name}
                    </span>
                  </motion.div>

                  {/* Confidence score */}
                  <div style={{
                    background: 'rgba(255,255,255,0.04)',
                    border: '1px solid rgba(255,255,255,0.07)',
                    borderRadius: '10px',
                    padding: '12px 16px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    marginBottom: '1.5rem'
                  }}>
                    <span style={{ fontSize: '11px', color: '#6b7280', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.08em' }}>Similarity Score</span>
                    <span style={{
                      fontSize: '13px',
                      fontWeight: 800,
                      color: clusterResult.confidence >= 0.85 ? '#34d399' : clusterResult.confidence >= 0.65 ? '#fbbf24' : '#f87171'
                    }}>
                      {(clusterResult.confidence * 100).toFixed(1)}%
                    </span>
                  </div>

                  <button
                    onClick={() => setClusterModalOpen(false)}
                    style={{
                      width: '100%',
                      padding: '11px',
                      borderRadius: '10px',
                      background: 'linear-gradient(135deg, #7c3aed 0%, #06b6d4 100%)',
                      border: 'none',
                      color: 'white',
                      fontWeight: 700,
                      fontSize: '13px',
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      gap: '6px'
                    }}
                  >
                    <CheckCircle2 size={15} />
                    Got it
                  </button>
                </>
              ) : (
                /* New cluster candidate */
                <>
                  <motion.div
                    initial={{ scale: 0 }}
                    animate={{ scale: 1 }}
                    transition={{ delay: 0.15, type: 'spring', stiffness: 400, damping: 20 }}
                    style={{
                      width: '56px',
                      height: '56px',
                      borderRadius: '16px',
                      background: 'linear-gradient(135deg, rgba(6,182,212,0.25) 0%, rgba(16,185,129,0.15) 100%)',
                      border: '1px solid rgba(6,182,212,0.4)',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      marginBottom: '1.25rem',
                      boxShadow: '0 0 20px rgba(6,182,212,0.2)'
                    }}
                  >
                    <Sparkles size={24} style={{ color: '#22d3ee' }} />
                  </motion.div>

                  <div style={{ fontSize: '10px', fontWeight: 700, color: '#22d3ee', textTransform: 'uppercase', letterSpacing: '0.15em', marginBottom: '0.4rem' }}>
                    New Cluster Candidate
                  </div>
                  <h2 style={{ fontSize: '1.35rem', fontWeight: 800, color: '#f9fafb', marginBottom: '0.75rem', lineHeight: 1.3 }}>
                    No Matching Cluster Found
                  </h2>
                  <p style={{ fontSize: '13px', color: '#6b7280', lineHeight: 1.6, marginBottom: '1.5rem' }}>
                    This incident doesn't closely match any existing cluster. It may become the seed of a new cluster after the next clustering run.
                  </p>

                  <div style={{
                    background: 'rgba(6,182,212,0.06)',
                    border: '1px solid rgba(6,182,212,0.15)',
                    borderRadius: '10px',
                    padding: '12px 16px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    marginBottom: '1.5rem'
                  }}>
                    <span style={{ fontSize: '11px', color: '#6b7280', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.08em' }}>Best Similarity</span>
                    <span style={{ fontSize: '13px', fontWeight: 800, color: '#f87171' }}>
                      {(clusterResult.confidence * 100).toFixed(1)}%
                    </span>
                  </div>

                  <button
                    onClick={() => setClusterModalOpen(false)}
                    style={{
                      width: '100%',
                      padding: '11px',
                      borderRadius: '10px',
                      background: 'rgba(6,182,212,0.15)',
                      border: '1px solid rgba(6,182,212,0.3)',
                      color: '#22d3ee',
                      fontWeight: 700,
                      fontSize: '13px',
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      gap: '6px'
                    }}
                  >
                    <X size={15} />
                    Dismiss
                  </button>
                </>
              )}
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

export default App;
