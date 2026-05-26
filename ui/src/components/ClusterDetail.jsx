import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { ArrowLeft, Search, Loader, Filter, ChevronLeft, ChevronRight } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

const API_BASE_URL = '/api/v1';

const ClusterDetail = ({ cluster, onBack }) => {
  const [incidents, setIncidents] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const limit = 10;

  useEffect(() => {
    const fetchIncidents = async () => {
      setLoading(true);
      setError(null);
      try {
        const skip = (page - 1) * limit;
        const response = await axios.get(`${API_BASE_URL}/clusters/${cluster.cluster_id}/incidents`, {
          params: { skip, limit, search }
        });
        setIncidents(response.data.items);
        setTotal(response.data.total);
      } catch (err) {
        console.error(err);
        setError('Failed to load incidents.');
      } finally {
        setLoading(false);
      }
    };

    const timer = setTimeout(() => {
      fetchIncidents();
    }, 300); // debounce search

    return () => clearTimeout(timer);
  }, [cluster.cluster_id, page, search]);

  const totalPages = Math.ceil(total / limit) || 1;

  const handleSearchChange = (e) => {
    setSearch(e.target.value);
    setPage(1);
  };

  return (
    <div className="space-y-6">
      {/* Header Panel */}
      <div className="flex items-center justify-between glass py-4 px-6 border border-white/5">
        <div className="flex items-center gap-4">
          <button 
            onClick={onBack}
            className="p-2.5 rounded-lg bg-white/5 hover:bg-white/10 text-gray-500 hover:text-gray-900 transition-all border border-white/5"
          >
            <ArrowLeft size={18} />
          </button>
          <div>
            <div className="text-[9px] font-bold text-accent uppercase tracking-widest mb-1">Cluster {cluster.cluster_id}</div>
            <h2 className="text-xl font-bold text-gray-900">{cluster.cluster_name || `Cluster ${cluster.cluster_id}`}</h2>
          </div>
        </div>
        <div className="text-right bg-white/5 border border-white/5 px-4 py-2 rounded-lg">
          <div className="text-xl font-extrabold text-accent leading-none">{cluster.incident_count}</div>
          <div className="text-[8px] font-bold text-gray-500 uppercase tracking-widest mt-1">Incidents</div>
        </div>
      </div>

      {/* Toolbar */}
      <div className="flex flex-col sm:flex-row gap-4 items-center justify-between">
        <div className="relative w-full sm:w-72">
          <Search className="absolute left-4 top-1/2 -translate-y-1/2 text-accent" size={18} />
          <input 
            type="text"
            placeholder="Search incident descriptions..."
            className="search-input w-full pl-12 pr-12 py-3 text-sm text-gray-900 placeholder-gray-400"
            value={search}
            onChange={handleSearchChange}
          />
          {search && (
            <button 
              onClick={() => handleSearchChange({ target: { value: '' } })}
              className="absolute right-4 top-1/2 -translate-y-1/2 text-gray-400 hover:text-accent font-bold text-xs bg-white/5 hover:bg-white/10 px-2 py-1 rounded transition-all"
            >
              Clear
            </button>
          )}
        </div>
        <div className="flex items-center gap-2 text-xs text-gray-500 bg-white/5 px-4 py-2 rounded-lg border border-white/5">
          <Filter size={14} className="text-accent" />
          <span className="font-bold uppercase tracking-wider text-gray-500">Filters Active</span>
        </div>
      </div>

      {/* Enterprise Data Table */}
      <div className="enterprise-table-container relative">
        <div className="overflow-x-auto">
          <table className="enterprise-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Short Description</th>
                <th>Category</th>
                <th>Subcategory</th>
                <th>Assigned Group</th>
                <th>Similarity</th>
              </tr>
            </thead>
            <tbody>
              <AnimatePresence mode="wait">
                {loading ? (
                  <motion.tr key="loading" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
                    <td colSpan="6" className="py-16 text-center">
                      <div className="flex justify-center mb-4"><Loader className="animate-spin text-accent" size={24} /></div>
                      <span className="text-gray-500 text-xs font-semibold">Analyzing cluster taxonomy members...</span>
                    </td>
                  </motion.tr>
                ) : error ? (
                  <motion.tr key="error" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
                    <td colSpan="6" className="py-12 text-center text-critical font-semibold">
                      {error}
                    </td>
                  </motion.tr>
                ) : incidents.length === 0 ? (
                  <motion.tr key="empty" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
                    <td colSpan="6" className="py-16 text-center text-gray-500 font-medium">
                      No matching incidents resolved inside this cluster.
                    </td>
                  </motion.tr>
                ) : (
                  incidents.map((incident, idx) => (
                    <motion.tr 
                      key={incident.incident_id}
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: idx * 0.02 }}
                    >
                      <td className="font-bold text-gray-900">INC{incident.incident_id.toString().padStart(5, '0')}</td>
                      <td className="text-gray-900 font-semibold max-w-[240px] truncate" title={incident.short_description}>
                        {incident.short_description}
                      </td>
                      <td>
                        <span className="px-2 py-0.5 bg-white/5 border border-white/5 text-gray-900 rounded text-[10px] font-bold uppercase tracking-wider">{incident.category_name || '-'}</span>
                      </td>
                      <td>
                        <span className="px-2 py-0.5 bg-white/5 border border-white/5 text-gray-900 rounded text-[10px] font-bold uppercase tracking-wider">{incident.subcategory_name || '-'}</span>
                      </td>
                      <td className="font-bold text-gray-900 max-w-[150px] truncate" title={incident.assignment_group_name || '-'}>
                        {incident.assignment_group_name || '-'}
                      </td>
                      <td>
                        {incident.similarity_score !== null ? (
                           <div className="flex items-center gap-2">
                             <div className="w-16 h-1 bg-white/5 rounded-full overflow-hidden">
                               <div 
                                 className="h-full" 
                                 style={{ 
                                   width: `${Math.max(0, incident.similarity_score * 100)}%`,
                                   backgroundColor: 'var(--color-accent)'
                                 }} 
                               />
                             </div>
                             <span className="text-[10px] font-extrabold text-accent">{(incident.similarity_score * 100).toFixed(0)}%</span>
                           </div>
                        ) : '-'}
                      </td>
                    </motion.tr>
                  ))
                )}
              </AnimatePresence>
            </tbody>
          </table>
        </div>
        
        {/* Pagination Controls */}
        {!loading && !error && incidents.length > 0 && (
          <div className="px-6 py-2.5 border-t border-white/5 bg-black/15 flex items-center justify-between">
            <span className="text-[10px] font-bold text-gray-500 uppercase tracking-wider">
              Showing <span className="text-gray-900 font-extrabold">{(page - 1) * limit + 1}</span> to <span className="text-gray-900 font-extrabold">{Math.min(page * limit, total)}</span> of <span className="text-gray-900 font-extrabold">{total}</span>
            </span>
            <div className="flex items-center gap-2">
              <button 
                onClick={() => setPage(p => Math.max(1, p - 1))}
                disabled={page === 1}
                className="p-1.5 rounded-lg bg-white/5 border border-white/5 text-gray-500 hover:text-accent disabled:opacity-30 disabled:cursor-not-allowed transition-all"
              >
                <ChevronLeft size={14} />
              </button>
              <span className="px-3 py-1.5 text-xs font-bold text-gray-900">{page} / {totalPages}</span>
              <button 
                onClick={() => setPage(p => Math.min(totalPages, p + 1))}
                disabled={page === totalPages}
                className="p-1.5 rounded-lg bg-white/5 border border-white/5 text-gray-500 hover:text-accent disabled:opacity-30 disabled:cursor-not-allowed transition-all"
              >
                <ChevronRight size={14} />
              </button>
            </div>
          </div>
        )}
      </div>
      {/* 4cm bottom breathing spacer */}
      <div style={{ height: '4cm' }} />
    </div>
  );
};

export default ClusterDetail;
