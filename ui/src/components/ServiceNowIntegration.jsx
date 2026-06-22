import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { 
  GitMerge, 
  Activity, 
  Database, 
  RefreshCw, 
  CheckCircle, 
  AlertCircle, 
  Search, 
  Layers, 
  Clock 
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

const API_BASE_URL = '/api/v1';

export default function ServiceNowIntegration() {
  const [incidents, setIncidents] = useState([]);
  const [loading, setLoading] = useState(false);
  const [syncLoading, setSyncLoading] = useState(false);
  const [resetLoading, setResetLoading] = useState(false);
  const [rebuildLoading, setRebuildLoading] = useState(false);
  const [error, setError] = useState(null);
  const [successMsg, setSuccessMsg] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');

  // Fetch all incidents from simulated ServiceNow database
  const fetchServiceNowIncidents = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await axios.get(`${API_BASE_URL}/servicenow/incidents`, {
        headers: {
          'Cache-Control': 'no-cache',
          'Pragma': 'no-cache'
        },
        params: {
          _: Date.now()
        }
      });
      setIncidents(res.data);
    } catch (err) {
      console.error(err);
      setError("Failed to fetch operational tickets from ServiceNow simulated instance.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchServiceNowIncidents();
  }, []);

  const handleSync = async () => {
    setSyncLoading(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const res = await axios.post(`${API_BASE_URL}/servicenow/sync`);
      setSuccessMsg(res.data.message);
      await fetchServiceNowIncidents();
    } catch (err) {
      console.error(err);
      setError(err.response?.data?.detail || "Failed to synchronize ServiceNow data with ChromaDB.");
    } finally {
      setSyncLoading(false);
    }
  };

  const handleResetAndSeed = async () => {
    setResetLoading(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const res = await axios.post(`${API_BASE_URL}/servicenow/reset-and-seed`);
      setSuccessMsg(res.data.message);
      await fetchServiceNowIncidents();
    } catch (err) {
      console.error(err);
      setError(err.response?.data?.detail || "Failed to reset and seed ServiceNow.");
    } finally {
      setResetLoading(false);
    }
  };

  const handleRebuild = async () => {
    setRebuildLoading(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const res = await axios.post(`${API_BASE_URL}/servicenow/rebuild`);
      setSuccessMsg(res.data.message);
      await fetchServiceNowIncidents();
    } catch (err) {
      console.error(err);
      setError(err.response?.data?.detail || "Failed to rebuild ServiceNow pipeline.");
    } finally {
      setRebuildLoading(false);
    }
  };

  // Filter incidents in search
  const filteredIncidents = incidents.filter(inc => {
    const term = searchQuery.toLowerCase();
    return (
      inc.number.toLowerCase().includes(term) ||
      inc.short_description.toLowerCase().includes(term) ||
      inc.description.toLowerCase().includes(term) ||
      inc.u_service.toLowerCase().includes(term) ||
      inc.category.toLowerCase().includes(term) ||
      inc.subcategory.toLowerCase().includes(term)
    );
  });

  return (
    <div className="space-y-6 h-full">
      {/* Header Info */}
      <div>
        <h1 className="text-3xl font-extrabold text-gray-900 mb-2 flex items-center gap-3">
          ServiceNow <span className="gradient-text">Integration Portal</span>
        </h1>
        <p className="text-sm text-gray-600 max-w-2xl leading-relaxed">
          Manage, feed, and synchronize enterprise incident records from simulated ServiceNow platform tables directly to your high-performance ChromaDB vector index.
        </p>
      </div>

      {/* Integration Platform Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        
        {/* Card 1: ServiceNow API Status */}
        <motion.div 
          initial={{ opacity: 0, y: 15 }} 
          animate={{ opacity: 1, y: 0 }} 
          transition={{ delay: 0.05 }}
          className="glass p-5 flex flex-col justify-between border border-white/5 bg-[#1F2937]/50 relative overflow-hidden group min-h-[140px]"
        >
          <div className="flex justify-between items-start z-10">
            <div className="p-2.5 rounded-lg bg-white/5 text-accent flex items-center justify-center">
              <Activity size={18} />
            </div>
            <div className="px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider border bg-emerald-600/10 text-emerald-400 border-emerald-500/20 flex items-center gap-1">
              <div className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
              ONLINE 200 OK
            </div>
          </div>
          <div className="z-10 mt-4">
            <span className="text-[9px] text-gray-500 font-bold uppercase tracking-widest block">Simulated Platform</span>
            <span className="text-base font-extrabold text-gray-900 block mt-0.5">ServiceNow dev10928</span>
            <span className="text-[10px] text-gray-400 mt-1 block">API: <code>/api/now/table/incident</code></span>
          </div>
          <div className="absolute top-0 right-0 w-24 h-24 bg-accent/5 blur-2xl rounded-full -mr-12 -mt-12" />
        </motion.div>

        {/* Card 2: ChromaDB Index Status */}
        <motion.div 
          initial={{ opacity: 0, y: 15 }} 
          animate={{ opacity: 1, y: 0 }} 
          transition={{ delay: 0.1 }}
          className="glass p-5 flex flex-col justify-between border border-white/5 bg-[#1F2937]/50 relative overflow-hidden group min-h-[140px]"
        >
          <div className="flex justify-between items-start z-10">
            <div className="p-2.5 rounded-lg bg-white/5 text-accent flex items-center justify-center">
              <Database size={18} />
            </div>
            <div className="px-2 py-0.5 rounded bg-violet-600/10 border border-violet-500/20 text-[9px] font-bold text-violet-400 uppercase tracking-widest">
              PERSISTENT CLIENT
            </div>
          </div>
          <div className="z-10 mt-4">
            <span className="text-[9px] text-violet-400 font-bold uppercase tracking-widest block">Vector Storage</span>
            <span className="text-base font-extrabold text-gray-900 block mt-0.5">ChromaDB Store Active</span>
            <span className="text-[10px] text-gray-400 mt-1 block">Collection: <code>servicenow_incidents</code></span>
          </div>
          <div className="absolute top-0 right-0 w-24 h-24 bg-violet-500/5 blur-2xl rounded-full -mr-12 -mt-12" />
        </motion.div>

        {/* Card 3: Ingestion Statistics */}
        <motion.div 
          initial={{ opacity: 0, y: 15 }} 
          animate={{ opacity: 1, y: 0 }} 
          transition={{ delay: 0.15 }}
          className="glass p-5 flex flex-col justify-between border border-white/5 bg-[#1F2937]/50 relative overflow-hidden group min-h-[140px]"
        >
          <div className="flex justify-between items-start z-10">
            <div className="p-2.5 rounded-lg bg-white/5 text-accent flex items-center justify-center">
              <Layers size={18} />
            </div>
          <div className="px-2 py-0.5 rounded bg-amber-600/10 border border-amber-500/20 text-[9px] font-bold text-amber-400 uppercase tracking-widest">
              LIVE COUNT
            </div>
          </div>
          <div className="z-10 mt-4">
            <span className="text-[9px] text-amber-400 font-bold uppercase tracking-widest block">Incident Metrics</span>
              <span className="text-base font-extrabold text-gray-900 block mt-0.5">
              {incidents.length} Tickets Loaded
            </span>
            <span className="text-[10px] text-gray-400 mt-1 block">Search Metric: **Cosine Similarity**</span>
          </div>
          <div className="absolute top-0 right-0 w-24 h-24 bg-amber-500/5 blur-2xl rounded-full -mr-12 -mt-12" />
        </motion.div>

      </div>

      {/* Integration Control Panel */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mt-6">

        {/* Full Pipeline Rebuild */}
        <motion.div
          initial={{ opacity: 0, scale: 0.98 }}
          animate={{ opacity: 1, scale: 1 }}
          className="glass p-6 bg-[#1F2937]/40 border border-white/5 flex flex-col justify-between md:col-span-2"
        >
          <div>
            <h3 className="text-sm font-bold text-gray-900 uppercase tracking-wider flex items-center gap-2 mb-2">
              <GitMerge size={15} className="text-violet-400" />
              Rebuild ServiceNow, ChromaDB, and Clusters
            </h3>
            <p className="text-xs text-gray-500 leading-relaxed mb-4">
              Runs the full pipeline in the correct order: clear ServiceNow, seed the 150 JSON incidents, sync embeddings into ChromaDB, then rerun HDBSCAN clustering.
            </p>
          </div>
          <button
            onClick={handleRebuild}
            disabled={rebuildLoading || resetLoading || syncLoading || loading}
            className="w-full flex items-center justify-center gap-2 text-xs py-2.5 px-4 font-bold rounded-lg text-white transition-all border active:scale-95"
            style={{
              background: 'linear-gradient(135deg, #7c3aed 0%, #06b6d4 100%)',
              borderColor: 'rgba(124, 58, 237, 0.4)',
              cursor: (rebuildLoading || resetLoading || syncLoading || loading) ? 'not-allowed' : 'pointer',
              opacity: (rebuildLoading || resetLoading || syncLoading || loading) ? 0.6 : 1
            }}
          >
            {rebuildLoading ? (
              <RefreshCw size={14} className="animate-spin" />
            ) : (
              <GitMerge size={14} />
            )}
            {rebuildLoading ? 'Rebuilding Pipeline...' : 'Rebuild Everything'}
          </button>
        </motion.div>

        {/* Reset and Seed ServiceNow */}
        <motion.div 
          initial={{ opacity: 0, scale: 0.98 }}
          animate={{ opacity: 1, scale: 1 }}
          className="glass p-6 bg-[#1F2937]/40 border border-white/5 flex flex-col justify-between"
        >
          <div>
            <h3 className="text-sm font-bold text-gray-900 uppercase tracking-wider flex items-center gap-2 mb-2">
              <RefreshCw size={15} className="text-emerald-400" />
              Reset to 150 seed records
            </h3>
            <p className="text-xs text-gray-500 leading-relaxed mb-4">
              Clears all incident records in the connected ServiceNow instance and reloads exactly the 150 records from the local JSON seed file, including priority.
            </p>
          </div>
          <button
            onClick={handleResetAndSeed}
            disabled={resetLoading || syncLoading || loading}
            className="btn-primary w-full flex items-center justify-center gap-2 text-xs py-2.5"
            style={{ opacity: (resetLoading || syncLoading || loading) ? 0.6 : 1 }}
          >
            {resetLoading ? (
              <RefreshCw size={14} className="animate-spin" />
            ) : (
              <RefreshCw size={14} />
            )}
            {resetLoading ? 'Resetting ServiceNow...' : 'Reset and Seed 150 Records'}
          </button>
        </motion.div>

        {/* Sync ServiceNow with ChromaDB */}
        <motion.div 
          initial={{ opacity: 0, scale: 0.98 }}
          animate={{ opacity: 1, scale: 1 }}
          className="glass p-6 bg-[#1F2937]/40 border border-white/5 flex flex-col justify-between"
        >
          <div>
            <h3 className="text-sm font-bold text-violet-400 uppercase tracking-wider flex items-center gap-2 mb-2">
              <RefreshCw size={15} className="text-violet-400" />
              Synchronize ServiceNow to ChromaDB
            </h3>
            <p className="text-xs text-gray-500 leading-relaxed mb-4">
              Fetches all incident records from ServiceNow, generates sentence-transformer embeddings in Python, and indexes vectors in ChromaDB for clustering.
            </p>
          </div>
          <button
            onClick={handleSync}
            disabled={syncLoading || loading}
            className="w-full flex items-center justify-center gap-2 text-xs py-2.5 px-4 font-bold rounded-lg text-white transition-all border active:scale-95"
            style={{ 
              background: 'linear-gradient(135deg, #7c3aed 0%, #06b6d4 100%)',
              borderColor: 'rgba(124, 58, 237, 0.4)',
              cursor: (syncLoading || loading) ? 'not-allowed' : 'pointer',
              opacity: (syncLoading || loading) ? 0.6 : 1
            }}
          >
            {syncLoading ? (
              <RefreshCw size={14} className="animate-spin" />
            ) : (
              <RefreshCw size={14} />
            )}
            {syncLoading ? 'Syncing Vectors & DB...' : 'Sync ServiceNow with ChromaDB'}
          </button>
        </motion.div>

      </div>

      {/* Notifications Alert Banner */}
      <AnimatePresence mode="wait">
        {error && (
          <motion.div 
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            className="p-4 rounded-lg bg-critical/10 border border-critical/20 text-critical text-xs flex items-start gap-3"
          >
            <AlertCircle size={16} className="shrink-0 mt-0.5" />
            <div>
              <span className="font-bold block uppercase tracking-wider text-[10px] mb-0.5">Pipeline Error</span>
              {error}
            </div>
          </motion.div>
        )}

        {successMsg && (
          <motion.div 
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            className="p-4 rounded-lg bg-emerald-600/10 border border-emerald-500/20 text-emerald-400 text-xs flex items-start gap-3"
          >
            <CheckCircle size={16} className="shrink-0 mt-0.5" />
            <div>
              <span className="font-bold block uppercase tracking-wider text-[10px] mb-0.5">Pipeline Synced</span>
              {successMsg}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Live Ticket Explorer */}
      <motion.div 
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.2 }}
        className="glass p-6 mt-6 border border-white/5"
      >
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
          <h2 className="text-sm font-bold text-gray-900 uppercase tracking-wider flex items-center gap-2">
            <Layers size={16} className="text-accent" />
            ServiceNow operational Ticket Explorer
          </h2>
          
          {/* Table Search */}
          <div className="relative">
            <input 
              type="text" 
              placeholder="Search ServiceNow tickets..." 
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="search-input text-xs"
              style={{
                width: '10cm',
                paddingLeft: '2.5rem',
                height: '34px',
                borderRadius: '8px'
              }}
            />
            <Search size={14} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-gray-500" />
          </div>
        </div>

        {/* Live Table */}
        <div className="enterprise-table-container">
          {loading ? (
            <div className="p-12 text-center text-gray-500 text-xs flex flex-col items-center gap-3">
              <RefreshCw size={22} className="animate-spin text-accent" />
              Loading ServiceNow Operational Records...
            </div>
          ) : filteredIncidents.length === 0 ? (
            <div className="p-12 text-center text-gray-500 text-xs">
              No simulated incident tickets found in the ServiceNow database. Let's feed database records first.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="enterprise-table">
                <thead>
                  <tr>
                    <th>Ticket</th>
                    <th>Short Description</th>
                    <th>Service & Offering</th>
                    <th>Category & Subcategory</th>
                    <th>Created</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredIncidents.map((inc) => (
                    <tr key={inc.sys_id}>
                      <td className="font-extrabold text-gray-100">{inc.number}</td>
                      <td>
                        <div className="font-medium text-gray-200">{inc.short_description}</div>
                        <div className="text-[10px] text-gray-500 max-w-sm truncate mt-0.5">{inc.description}</div>
                      </td>
                      <td>
                        <div className="font-bold text-xs text-accent">{inc.u_service}</div>
                        <div className="text-[10px] text-gray-400 mt-0.5">{inc.u_service_offering}</div>
                      </td>
                      <td>
                        <div className="font-semibold text-xs text-gray-300">{inc.category}</div>
                        <div className="text-[10px] text-gray-400 mt-0.5">{inc.subcategory}</div>
                      </td>
                      <td className="text-xs text-gray-500">
                        <div className="flex items-center gap-1">
                          <Clock size={12} />
                          {inc.sys_created_on ? inc.sys_created_on.slice(0, 16).replace('T', ' ') : 'N/A'}
                        </div>
                      </td>
                      <td>
                        <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider bg-emerald-600/10 text-emerald-400 border border-emerald-500/20">
                          INDEXED CHROMA
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </motion.div>
      
      {/* 5cm bottom breathing spacer */}
      <div style={{ height: '5cm' }} />
    </div>
  );
}
