import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Network, Search, Layers, Loader, ChevronDown, Folder } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

const API_BASE_URL = '/api/v1';

const ClusterOverview = ({ onSelectCluster }) => {
  const [superClusters, setSuperClusters] = useState([]);
  const [liveIncidentCount, setLiveIncidentCount] = useState(0);
  const [clusteredIncidentCount, setClusteredIncidentCount] = useState(0);
  const [noiseIncidentCount, setNoiseIncidentCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [search, setSearch] = useState('');
  const [expandedSuperClusters, setExpandedSuperClusters] = useState({});

  useEffect(() => {
    const fetchData = async () => {
      try {
        // Fetch super-clusters
        const response = await axios.get(`${API_BASE_URL}/clusters/super`);
        setSuperClusters(response.data);
      } catch (err) {
        console.error(err);
        setError('Failed to load clusters.');
      }

      try {
        // Fetch debug-counts for consistent and correct statistics
        const countsRes = await axios.get(`${API_BASE_URL}/servicenow/debug-counts`);
        setLiveIncidentCount(countsRes.data.servicenow_incidents);
        setClusteredIncidentCount(countsRes.data.cluster_members);
        setNoiseIncidentCount(countsRes.data.noise_incidents);
      } catch (err) {
        console.warn('Failed to fetch debug counts:', err);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  const toggleSuperCluster = (id) => {
    setExpandedSuperClusters(prev => ({
      ...prev,
      [id]: !prev[id]
    }));
  };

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

  if (superClusters.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-64 glass border border-dashed">
        <Search size={32} className="text-gray-600 mb-4" />
        <h3 className="text-sm font-bold text-gray-900 mb-1">No Clusters Found</h3>
        <p className="text-gray-500 text-xs">Awaiting execution of the machine learning clustering pipeline.</p>
      </div>
    );
  }

  // Local filtering based on search query
  const filteredSuperClusters = superClusters.map(sc => {
    if (!search.trim()) {
      return { ...sc, matched: true, filteredClusters: sc.clusters || [] };
    }

    const term = search.toLowerCase();
    const scNameMatch = sc.super_cluster_name.toLowerCase().includes(term);
    const scSummaryMatch = (sc.summary || '').toLowerCase().includes(term);

    const matchedClusters = (sc.clusters || []).filter(c => {
      const cName = (c.cluster_name || `Cluster ${c.cluster_id}`).toLowerCase();
      const cSummary = (c.summary || '').toLowerCase();
      const cRootCause = (c.root_cause || '').toLowerCase();
      const cGroup = (c.assignment_group || '').toLowerCase();
      return cName.includes(term) || cSummary.includes(term) || cRootCause.includes(term) || cGroup.includes(term);
    });

    if (scNameMatch || scSummaryMatch || matchedClusters.length > 0) {
      return {
        ...sc,
        matched: true,
        filteredClusters: matchedClusters.length > 0 ? matchedClusters : sc.clusters || []
      };
    }

    return { ...sc, matched: false, filteredClusters: [] };
  }).filter(sc => sc.matched);

  // Count total displayed/found clusters
  const totalClustersFound = filteredSuperClusters.reduce((sum, sc) => sum + sc.filteredClusters.length, 0);
  const totalClusters = superClusters.reduce((sum, sc) => sum + (sc.clusters || []).length, 0);

  return (
    <div className="space-y-6">
      {/* Header Panel */}
      <div className="flex justify-between items-start gap-4 w-full">
        <div>
          <h1 className="text-3xl font-extrabold text-gray-900 mb-2">
            AI Incident <span className="gradient-text">Clustering</span>
          </h1>
          <p className="text-sm text-gray-600 max-w-2xl leading-relaxed">
            Explore hierarchical semantic clusters. High-level super-clusters group related sub-issues automatically identified by our ML pipeline.
          </p>
        </div>

        {/* Total Incident Count Card */}
        <div className="glass px-5 py-3 border border-white/5 bg-[#1F2937]/50 rounded-xl flex items-center gap-3.5 shadow-sm shrink-0">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-lg bg-accent/10 text-accent flex items-center justify-center">
              <Network size={20} className="text-accent" />
            </div>
            <div>
              <span className="text-[10px] text-gray-500 font-extrabold uppercase tracking-widest block">Live ServiceNow Incidents</span>
              <span className="text-2xl font-black text-gray-900 block mt-0.5 leading-none">
                {liveIncidentCount}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="glass px-4 py-3 border border-white/5 bg-[#1F2937]/50 rounded-xl">
          <span className="text-[10px] text-gray-500 font-extrabold uppercase tracking-widest block">Super-Clusters / Sub-Clusters</span>
          <span className="text-2xl font-black text-gray-950 block mt-0.5 leading-none">
            {superClusters.length} <span className="text-sm font-normal text-gray-500">/ {totalClusters}</span>
          </span>
        </div>
        <div className="glass px-4 py-3 border border-white/5 bg-[#1F2937]/50 rounded-xl">
          <span className="text-[10px] text-gray-500 font-extrabold uppercase tracking-widest block">Clustered Incidents</span>
          <span className="text-2xl font-black text-gray-955 block mt-0.5 leading-none">{clusteredIncidentCount}</span>
        </div>
        <div className="glass px-4 py-3 border border-white/5 bg-[#1F2937]/50 rounded-xl">
          <span className="text-[10px] text-gray-500 font-extrabold uppercase tracking-widest block">Noise Incidents (Unclustered)</span>
          <span className="text-2xl font-black text-gray-955 block mt-0.5 leading-none">{noiseIncidentCount}</span>
        </div>
      </div>

      {/* Toolbar / Search Section */}
      <div className="flex flex-col sm:flex-row gap-4 items-center justify-between">
        <div className="relative w-full sm:w-72">
          <Search className="absolute left-4 top-1/2 -translate-y-1/2 text-accent" size={18} />
          <input
            type="text"
            placeholder="Filter clusters by name, summary..."
            className="search-input w-full pl-12 pr-12 py-3 text-sm text-gray-905 placeholder-gray-400"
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
            {totalClustersFound} of {totalClusters} Sub-Clusters Found
          </span>
        </div>
      </div>

      {filteredSuperClusters.length === 0 ? (
        <div className="flex flex-col items-center justify-center h-48 glass border border-dashed rounded-xl">
          <Search size={28} className="text-gray-600 mb-3" />
          <h3 className="text-sm font-bold text-gray-900 mb-1">No Matching Clusters</h3>
          <p className="text-gray-500 text-xs">Try adjusting your search criteria or keywords.</p>
        </div>
      ) : (
        <div className="space-y-6">
          {filteredSuperClusters.map((sc, idx) => {
            const isExpanded = !!expandedSuperClusters[sc.super_cluster_id] || search.trim().length > 0;
            return (
              <motion.div
                key={sc.super_cluster_id}
                initial={{ opacity: 0, y: 15 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: idx * 0.04 }}
                className="glass rounded-xl overflow-hidden border border-white/5 bg-[#1F2937]/30 shadow-md"
              >
                {/* Super Cluster Header (Accordion Button) */}
                <div
                  onClick={() => toggleSuperCluster(sc.super_cluster_id)}
                  className="flex flex-col sm:flex-row justify-between items-start sm:items-center p-6 gap-4 cursor-pointer hover:bg-white/5 active:bg-white/10 transition-colors select-none"
                >
                  <div className="flex items-start gap-4">
                    <div className="p-3 bg-accent/10 text-accent rounded-lg shrink-0">
                      <Folder size={24} className="text-accent" />
                    </div>
                    <div>
                      <h3 className="text-lg font-bold text-gray-905 flex items-center gap-2.5">
                        {sc.super_cluster_name}
                      </h3>
                      <p className="text-xs text-gray-500 mt-1 leading-relaxed max-w-2xl">
                        {sc.summary || 'Hierarchical grouping of related operational incidents.'}
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center gap-4 w-full sm:w-auto justify-between sm:justify-end border-t sm:border-t-0 pt-3 sm:pt-0 border-white/5">
                    <div className="flex gap-2 shrink-0">
                      <span className="px-2.5 py-1 bg-white/5 border border-white/10 text-gray-400 text-[10px] font-bold uppercase tracking-wider rounded-full">
                        {sc.cluster_count} {sc.cluster_count === 1 ? 'Sub-Cluster' : 'Sub-Clusters'}
                      </span>
                      <span className="px-2.5 py-1 bg-accent/15 border border-accent/20 text-accent text-[10px] font-bold uppercase tracking-wider rounded-full">
                        {sc.total_incident_count} Incidents
                      </span>
                    </div>

                    <motion.div
                      animate={{ rotate: isExpanded ? 180 : 0 }}
                      transition={{ duration: 0.2 }}
                      className="text-gray-400 p-1 hover:text-accent rounded-full hover:bg-white/5"
                    >
                      <ChevronDown size={20} />
                    </motion.div>
                  </div>
                </div>

                {/* Sub-Clusters Expansion */}
                <AnimatePresence initial={false}>
                  {isExpanded && (
                    <motion.div
                      initial={{ height: 0, opacity: 0 }}
                      animate={{ height: 'auto', opacity: 1 }}
                      exit={{ height: 0, opacity: 0 }}
                      transition={{ duration: 0.25, ease: 'easeInOut' }}
                      className="border-t border-white/5 bg-[#1F2937]/10"
                    >
                      <div className="p-6">
                        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                          {sc.filteredClusters.map((cluster) => (
                            <motion.div
                              key={cluster.cluster_id}
                              whileHover={{ y: -3 }}
                              transition={{ duration: 0.15 }}
                              className="glass p-5 rounded-lg relative overflow-hidden group cursor-pointer border border-white/5 bg-[#1F2937]/60 shadow-sm hover:border-accent/40 transition-colors"
                              onClick={() => onSelectCluster(cluster)}
                            >
                              <div className="flex justify-between items-start mb-3 z-10 relative">
                                <div className="p-2 bg-white/5 rounded-md text-accent group-hover:scale-105 transition-all">
                                  <Layers size={18} />
                                </div>
                                <div className="px-2 py-0.5 bg-accent/10 border border-accent/20 text-accent text-[9px] font-bold uppercase tracking-wider rounded-full">
                                  {cluster.incident_count} Incidents
                                </div>
                              </div>

                              <h4 className="text-sm font-bold text-gray-905 mb-1.5 truncate z-10 relative">
                                {cluster.cluster_name || `Cluster ${cluster.cluster_id}`}
                              </h4>

                              <p className="text-[11px] text-gray-500 line-clamp-2 leading-relaxed z-10 relative">
                                {cluster.summary || 'No summary generated for this cluster.'}
                              </p>

                              {cluster.assignment_group && (
                                <div className="mt-3 pt-2.5 border-t border-white/5 text-[9px] text-gray-400 font-bold uppercase tracking-wider z-10 relative">
                                  Group: <span className="text-gray-300">{cluster.assignment_group}</span>
                                </div>
                              )}

                              <div className="absolute top-0 right-0 w-24 h-24 bg-accent/5 blur-2xl rounded-full -mr-12 -mt-12 group-hover:bg-accent/10 transition-all" />
                            </motion.div>
                          ))}
                        </div>
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>
              </motion.div>
            );
          })}
        </div>
      )}
      {/* Spacer */}
      <div style={{ height: '4cm' }} />
    </div>
  );
};

export default ClusterOverview;
