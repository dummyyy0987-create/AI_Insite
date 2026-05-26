import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Network, Search, Layers, Loader } from 'lucide-react';
import { motion } from 'framer-motion';

const API_BASE_URL = '/api/v1';

const ClusterOverview = ({ onSelectCluster }) => {
  const [clusters, setClusters] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [search, setSearch] = useState('');

  useEffect(() => {
    const fetchClusters = async () => {
      try {
        const response = await axios.get(`${API_BASE_URL}/clusters/`);
        setClusters(response.data);
      } catch (err) {
        console.error(err);
        setError('Failed to load clusters.');
      } finally {
        setLoading(false);
      }
    };
    fetchClusters();
  }, []);

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center h-64 text-gray-500">
        <Loader className="animate-spin mb-4 text-accent" size={32} />
        <p className="font-semibold text-sm">Retrieving Machine Learning Clusters...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-4 bg-critical/10 border border-critical/20 text-critical rounded-lg text-center font-medium shadow-sm">
        {error}
      </div>
    );
  }

  if (clusters.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-64 glass border border-dashed">
        <Search size={32} className="text-gray-600 mb-4" />
        <h3 className="text-sm font-bold text-gray-900 mb-1">No Clusters Found</h3>
        <p className="text-gray-500 text-xs">Awaiting execution of the machine learning clustering pipeline.</p>
      </div>
    );
  }

  // Local filtering based on search query
  const filteredClusters = clusters.filter(cluster => {
    const term = search.toLowerCase();
    const name = (cluster.cluster_name || `Cluster ${cluster.cluster_id}`).toLowerCase();
    const summary = (cluster.summary || '').toLowerCase();
    const rootCause = (cluster.root_cause || '').toLowerCase();
    const group = (cluster.assignment_group || '').toLowerCase();
    return name.includes(term) || summary.includes(term) || rootCause.includes(term) || group.includes(term);
  });

  return (
    <div className="space-y-6">
      {/* Header Panel */}
      <div className="flex justify-between items-start gap-4 w-full">
        <div>
          <h1 className="text-3xl font-extrabold text-gray-900 mb-2">
            AI Incident <span className="gradient-text">Clustering</span>
          </h1>
          <p className="text-sm text-gray-600 max-w-2xl leading-relaxed">
            Explore semantic clusters created automatically from incident embedding spaces. Review trending problem groups and root causes.
          </p>
        </div>

        {/* Total Incident Count Card */}
        <div className="glass px-5 py-3 border border-white/5 bg-[#1F2937]/50 rounded-xl flex items-center gap-3.5 shadow-sm shrink-0">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-lg bg-accent/10 text-accent flex items-center justify-center">
              <Network size={20} className="text-accent" />
            </div>
            <div>
              <span className="text-[10px] text-gray-500 font-extrabold uppercase tracking-widest block">Total Incidents</span>
              <span className="text-2xl font-black text-gray-900 block mt-0.5 leading-none">
                {clusters.reduce((sum, c) => sum + (c.incident_count || 0), 0)}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Toolbar / Search Section */}
      <div className="flex flex-col sm:flex-row gap-4 items-center justify-between">
        <div className="relative w-full sm:w-72">
          <Search className="absolute left-4 top-1/2 -translate-y-1/2 text-accent" size={18} />
          <input 
            type="text"
            placeholder="Filter clusters by name, summary, root cause..."
            className="search-input w-full pl-12 pr-12 py-3 text-sm text-gray-900 placeholder-gray-400"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          {search && (
            <button 
              onClick={() => setSearch('')}
              className="absolute right-4 top-1/2 -translate-y-1/2 text-gray-400 hover:text-accent font-bold text-xs bg-white/5 hover:bg-white/10 px-2 py-1 rounded transition-all"
            >
              Clear
            </button>
          )}
        </div>
        <div className="flex items-center gap-2 text-xs text-gray-500 bg-white/5 px-4 py-3 rounded-lg border border-white/5">
          <span className="font-bold uppercase tracking-wider text-gray-500">
            {filteredClusters.length} of {clusters.length} Clusters Found
          </span>
        </div>
      </div>

      {filteredClusters.length === 0 ? (
        <div className="flex flex-col items-center justify-center h-48 glass border border-dashed rounded-xl">
          <Search size={28} className="text-gray-600 mb-3" />
          <h3 className="text-sm font-bold text-gray-900 mb-1">No Matching Clusters</h3>
          <p className="text-gray-500 text-xs">Try adjusting your search criteria or keywords.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredClusters.map((cluster, idx) => (
            <motion.div
              key={cluster.cluster_id}
              initial={{ opacity: 0, y: 15 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: idx * 0.04 }}
              className="glass p-6 rounded-xl relative overflow-hidden group cursor-pointer border border-white/5 bg-[#1F2937]/50 shadow-sm hover:-translate-y-1 transition-all"
              onClick={() => onSelectCluster(cluster)}
            >
              <div className="flex justify-between items-start mb-4 z-10 relative">
                <div className="p-3 bg-white/5 rounded-lg text-accent group-hover:scale-105 transition-all">
                  <Layers size={22} />
                </div>
                <div className="px-2.5 py-1 bg-accent/10 border border-accent/20 text-accent text-[10px] font-bold uppercase tracking-wider rounded-full">
                  {cluster.incident_count} Incidents
                </div>
              </div>
              
              <h3 className="text-base font-bold text-gray-900 mb-2 truncate z-10 relative">
                {cluster.cluster_name || `Cluster ${cluster.cluster_id}`}
              </h3>
              
              <p className="text-xs text-gray-500 line-clamp-2 leading-relaxed z-10 relative">
                {cluster.summary || 'No summary generated for this cluster.'}
              </p>

              <div className="absolute top-0 right-0 w-32 h-32 bg-accent/5 blur-3xl rounded-full -mr-16 -mt-16 group-hover:bg-accent/10 transition-all" />
            </motion.div>
          ))}
        </div>
      )}
      {/* 4cm bottom breathing spacer */}
      <div style={{ height: '4cm' }} />
    </div>
  );
};

export default ClusterOverview;
