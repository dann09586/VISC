import React, { useState, useEffect } from 'react';
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, 
  Cell, PieChart, Pie, Legend, Treemap 
} from 'recharts';
import { 
  TrendingUp, Users, Target, Building2, ExternalLink, 
  BarChart3, PieChart as PieIcon, LayoutGrid, Activity,
  Calendar, Shield, Sword, AlertCircle, ChevronRight
} from 'lucide-react';
import * as api from '../api';
import FilterBar from '../components/FilterBar';
import SlideOver from '../components/SlideOver';
import ProfileContent from '../components/ProfileContent';
import IngestionViewer from '../components/IngestionViewer';
import { Upload } from 'lucide-react';
import { useToast } from '../components/Toast';

const Dashboard = () => {
  const toast = useToast();
  const [filters, setFilters] = useState({
    institution_id: '',
    gamme: '',
    paillasse: '',
    famille: '',
    annee: ''
  });
  const [options, setOptions] = useState({
    institutions: [],
    gammes: [],
    paillasses: [],
    familles: [],
    annees: []
  });
  const [metric, setMetric] = useState('value');
  const [totalCA, setTotalCA] = useState(0);
  const [caTrend, setCaTrend] = useState(null);
  const [marketShare, setMarketShare] = useState([]);
  const [successRate, setSuccessRate] = useState([]);
  const [huntingCalendar, setHuntingCalendar] = useState([]);
  const [loading, setLoading] = useState(true);

  // Slide-over state
  const [slideOver, setSlideOver] = useState({
    isOpen: false,
    type: null,
    id: null,
    title: '',
    subtitle: ''
  });

  // Ingestion state
  const [ingestionData, setIngestionData] = useState(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);

  // Load cascading filter options
  useEffect(() => {
    const loadOptions = async () => {
      try {
        const data = await api.fetchFilterOptions(filters);
        setOptions(data);
      } catch (e) {
        console.error("Error loading filter options:", e);
      }
    };
    loadOptions();
  }, [filters]);

  // Load KPIs and Hunting Calendar
  useEffect(() => {
    const loadData = async () => {
      setLoading(true);
      try {
        const caData = await api.fetchTotalCA(filters);
        const msData = await api.fetchMarketShare(filters, metric);
        const srData = await api.fetchSuccessRate(filters);
        const huntData = await api.fetchHuntingCalendar();
        
        setTotalCA(caData.ca_total);
        setCaTrend(caData.yoy_trend);
        setMarketShare(msData);
        setSuccessRate(srData);
        setHuntingCalendar(huntData);
      } catch (e) {
        console.error("Error loading Dashboard data:", e);
      } finally {
        setLoading(false);
      }
    };
    loadData();
  }, [filters, metric]);

  const handleFilterChange = (key, value) => {
    setFilters(prev => ({ ...prev, [key]: value }));
  };

  const clearFilters = () => {
    setFilters({ institution_id: '', gamme: '', paillasse: '', famille: '', annee: '' });
  };

  const handleDistributorClick = (data) => {
    const distId = data.distributeur_id || data.payload?.distributeur_id;
    const distName = data.distributeur || data.payload?.distributeur;
    
    if (!distId || distId === 0) return;
    setSlideOver({
      isOpen: true,
      type: 'distributor',
      id: distId,
      title: distName,
      subtitle: 'Profil Concurrent & Performance'
    });
  };

  const handleInstitutionClick = (id, name) => {
    setSlideOver({
      isOpen: true,
      type: 'institution',
      id: id || filters.institution_id,
      title: name || options.institutions.find(i => i.id == filters.institution_id)?.nom || 'Établissement',
      subtitle: 'Historique Tactique & Brief'
    });
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    setIsAnalyzing(true);
    try {
      const result = await api.preAnalyzeTenderFile(file);
      setIngestionData(result);
    } catch (err) {
      console.error("Analysis failed:", err);
      toast("Erreur lors de l'analyse du fichier.", "error");
    } finally {
      setIsAnalyzing(false);
      e.target.value = ''; // Reset input
    }
  };

  const handleIngestionSave = async (formattedData) => {
    try {
      await api.bulkInsertTenders(formattedData);
      setIngestionData(null);
      // Refresh global data
      const caData = await api.fetchTotalCA(filters);
      setTotalCA(caData.ca_total);
      const huntData = await api.fetchHuntingCalendar();
      setHuntingCalendar(huntData);
      toast("Données importées avec succès", "success");
    } catch (err) {
      console.error("Save failed:", err);
      toast("Erreur lors de l'enregistrement simultané.", "error");
    }
  };

  const COLORS = ['#0ea5e9', '#6366f1', '#a855f7', '#ec4899', '#f43f5e', '#f97316', '#eab308', '#22c55e', '#10b981', '#14b8a6', '#94a3b8'];

  // Custom Treemap Content (Fixed Lints)
  const CustomizedContent = (props) => {
    const { _root, depth, x, y, width, height, index, _payload, colors, name } = props;
    return (
      <g onClick={() => handleDistributorClick(props)}>
        <rect
          x={x}
          y={y}
          width={width}
          height={height}
          style={{
            fill: depth < 2 ? colors[index % colors.length] : 'none',
            stroke: '#fff',
            strokeWidth: 2 / (depth + 1),
            strokeOpacity: 1 / (depth + 1),
            cursor: 'pointer'
          }}
        />
        {width > 50 && height > 30 && (
          <text
            x={x + width / 2}
            y={y + height / 2}
            textAnchor="middle"
            fill="#fff"
            fontSize={11}
            fontWeight="bold"
            className="pointer-events-none uppercase tracking-tighter"
          >
            {name}
          </text>
        )}
      </g>
    );
  };

  return (
    <div className="space-y-8 animate-in fade-in duration-1000 pb-20">
      <div className="flex flex-col xl:flex-row xl:items-center justify-between gap-6">
        <div className="flex items-center gap-6">
          <div className="p-4 rounded-3xl bg-primary-500 text-white shadow-xl shadow-primary-500/20">
            <Activity size={32} />
          </div>
          <div>
            <h2 className="text-3xl font-extrabold text-[#0E2646] dark:text-white tracking-tight">
              VSIC Intelligence Dashboard
            </h2>
            <div className="flex items-center gap-2 text-slate-500 dark:text-slate-400 mt-1">
               <span className="text-xs font-black uppercase tracking-widest bg-slate-100 dark:bg-primary-950 px-2 py-0.5 rounded text-primary-600 dark:text-primary-400 border border-primary-100 dark:border-primary-900">GPS V2.5</span>
               <span className="w-1.5 h-1.5 rounded-full bg-accent-500" />
               <p className="text-sm font-bold">Pilotage Prédictif</p>
            </div>
          </div>
          {filters.institution_id && (
            <button 
              onClick={() => handleInstitutionClick()}
              className="px-6 py-3 rounded-2xl bg-slate-900 dark:bg-white text-white dark:text-slate-900 text-xs font-black uppercase tracking-widest flex items-center gap-2 hover:scale-105 active:scale-95 transition-all shadow-xl"
            >
              <Building2 size={16} />
              Focus Hôpital 360°
              <ExternalLink size={14} />
            </button>
          )}
        </div>

        <div className="flex items-center gap-4">
           <label className={`relative px-6 py-3 rounded-2xl bg-white dark:bg-slate-900 border-2 border-dashed border-slate-200 dark:border-slate-800 text-xs font-black uppercase tracking-widest flex items-center gap-2 cursor-pointer hover:border-primary-500 hover:text-primary-500 transition-all ${isAnalyzing ? 'opacity-50 cursor-wait' : ''}`}>
              <Upload size={16} />
              {isAnalyzing ? "Analyse..." : "Nouvel Import PV"}
              <input 
                type="file" 
                className="hidden" 
                accept=".csv,.xlsx,.pdf" 
                onChange={handleFileUpload} 
                disabled={isAnalyzing}
              />
           </label>
        </div>
      </div>

      <div className="flex flex-col lg:flex-row gap-4 items-center justify-between">
         <FilterBar 
            options={options} 
            filters={filters} 
            onChange={handleFilterChange} 
            onClear={clearFilters} 
          />
          
          <div className="flex p-1.5 bg-slate-100 dark:bg-slate-800 rounded-2xl border border-slate-200/50 dark:border-slate-700/50">
             <button 
                onClick={() => setMetric('value')}
                className={`px-4 py-2 rounded-xl text-[10px] font-black uppercase tracking-widest transition-all ${metric === 'value' ? 'bg-white dark:bg-slate-900 text-primary-500 shadow-md' : 'text-slate-400 hover:text-slate-600'}`}
             >
                Valeur (CA)
             </button>
             <button 
                onClick={() => setMetric('volume')}
                className={`px-4 py-2 rounded-xl text-[10px] font-black uppercase tracking-widest transition-all ${metric === 'volume' ? 'bg-white dark:bg-slate-900 text-primary-500 shadow-md' : 'text-slate-400 hover:text-slate-600'}`}
             >
                Volume (Lots)
             </button>
          </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-6 animate-slide-up" style={{animationDelay: "0.1s"}}>
        <KPICard 
          title="Chiffre d'Affaires" 
          value={`${totalCA.toLocaleString()} FCFA`} 
          icon={<TrendingUp className="text-emerald-500" size={20} />}
          trend="Impact Financier"
          yoyTrend={caTrend}
          loading={loading}
        />
        <KPICard 
          title="Concurrents Actifs" 
          value={marketShare.filter(i => i.distributeur !== 'AUTRES').length} 
          icon={<Users className="text-primary-500" size={20} />}
          trend="Densité concurrentielle"
          loading={loading}
        />
        <KPICard 
          title="Performance Victoire" 
          value={`${successRate.length > 0 ? (successRate.reduce((acc, curr) => acc + curr.taux_succes, 0) / successRate.length).toFixed(1) : 0}%`} 
          icon={<Target className="text-purple-500" size={20} />}
          trend="Taux de réussite global"
          loading={loading}
        />
        <KPICard 
          title="Part de Marché Top 1" 
          value={`${marketShare.length > 0 ? marketShare[0].part_relative : 0}%`} 
          icon={<LayoutGrid className="text-amber-500" size={20} />}
          trend={marketShare.length > 0 ? marketShare[0].distributeur : "N/A"}
          loading={loading}
        />
      </div>

      {/* NEW: HUNTING CALENDAR SECTION */}
      <div className="premium-card glass p-8 overflow-hidden bg-gradient-to-br from-slate-50 to-white dark:from-slate-950 dark:to-slate-900">
         <div className="flex items-center justify-between mb-8">
            <div className="space-y-1">
               <h3 className="text-xl font-black text-slate-800 dark:text-white uppercase tracking-tight flex items-center gap-3">
                 <Calendar className="text-primary-500" size={24} />
                 Calendrier de Chasse Proactif (2025-2027)
               </h3>
               <p className="text-xs font-bold text-slate-400">Anticipation des renouvellements d'équipements & fins de contrats</p>
            </div>
            <div className="flex items-center gap-4">
               <div className="flex items-center gap-2 px-3 py-1 bg-red-50 dark:bg-red-900/20 rounded-lg text-[10px] font-black text-red-600 dark:text-red-400 border border-red-100 dark:border-red-900/50">
                  <Sword size={12} /> CONQUÊTE
               </div>
               <div className="flex items-center gap-2 px-3 py-1 bg-emerald-50 dark:bg-emerald-900/20 rounded-lg text-[10px] font-black text-emerald-600 dark:text-emerald-400 border border-emerald-100 dark:border-emerald-900/50">
                  <Shield size={12} /> RÉTENTION
               </div>
            </div>
         </div>

         <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-6">
            {huntingCalendar.slice(0, 8).map(opp => (
               <div 
                 key={opp.id} 
                 onClick={() => handleInstitutionClick(opp.institution_id, opp.institution)}
                 className={`group relative p-5 rounded-3xl border-2 transition-all cursor-pointer hover:-translate-y-1 hover:shadow-2xl ${opp.posture === 'CONQUETE' ? 'border-red-100 bg-white hover:border-red-500/30' : 'border-emerald-100 bg-white hover:border-emerald-500/30'} dark:bg-slate-900 dark:border-slate-800`}
               >
                  <div className="flex justify-between items-start mb-4">
                     <span className={`px-2.5 py-1 rounded-lg text-[10px] font-black tracking-widest ${opp.urgency === 'HIGH' ? 'bg-orange-500 text-white animate-pulse' : 'bg-slate-100 text-slate-500'} dark:bg-slate-800`}>
                        {opp.annee_renouvellement}
                     </span>
                     {opp.posture === 'CONQUETE' ? <Sword className="text-red-400 opacity-30" size={20} /> : <Shield className="text-emerald-400 opacity-30" size={20} />}
                  </div>
                  <h4 className="text-sm font-black text-slate-800 dark:text-white truncate mb-1">{opp.institution}</h4>
                  <p className="text-[10px] font-bold text-slate-400 uppercase tracking-tight mb-4">{opp.produit_nom}</p>
                  
                  <div className="pt-4 border-t border-slate-50 dark:border-slate-800 flex items-center justify-between">
                     <div className="space-y-0.5">
                        <p className="text-[8px] font-black text-slate-300 uppercase tracking-widest">Actuel</p>
                        <p className={`text-[10px] font-black ${opp.posture === 'CONQUETE' ? 'text-red-600' : 'text-emerald-600'}`}>{opp.distributeur_actuel}</p>
                     </div>
                     <ChevronRight className={`opacity-0 group-hover:opacity-100 group-hover:translate-x-2 transition-all ${opp.posture === 'CONQUETE' ? 'text-red-500' : 'text-emerald-500'}`} size={16} />
                  </div>
               </div>
            ))}
            {huntingCalendar.length === 0 && (
               <div className="col-span-full py-12 flex flex-col items-center justify-center text-slate-400">
                  <AlertCircle size={40} className="mb-4 opacity-20" />
                  <p className="font-bold">Aucune opportunité détectée sur le périmètre actuel</p>
               </div>
            )}
         </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        <div className="lg:col-span-2 premium-card glass p-8 min-h-[500px] transition-all hover:shadow-2xl overflow-hidden group">
          <div className="flex items-center justify-between mb-8">
            <div className="space-y-1">
               <h3 className="text-xl font-black text-slate-800 dark:text-white uppercase tracking-tight flex items-center gap-3">
                 <LayoutGrid className="text-primary-500" size={24} />
                 Cartographie des Parts de Marché
               </h3>
               <p className="text-xs font-bold text-slate-400">Répartition hiérarchique par {metric === 'value' ? 'Chiffre d\'Affaires' : 'Nombre de victoires'}</p>
            </div>
            <div className="text-[10px] font-black text-primary-500 uppercase tracking-widest px-3 py-1.5 bg-primary-50 dark:bg-primary-900/20 rounded-xl border border-primary-100 dark:border-primary-900/50">Interactif (Drill-down)</div>
          </div>
          <div className="h-[380px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <Treemap
                data={marketShare}
                dataKey="montant_total"
                aspectRatio={4/3}
                stroke="#fff"
                content={<CustomizedContent colors={COLORS} />}
              >
                <Tooltip 
                  contentStyle={{ 
                    borderRadius: '16px', 
                    border: 'none', 
                    boxShadow: '0 20px 25px -5px rgba(0, 0, 0, 0.1)',
                    backgroundColor: '#fff',
                    padding: '12px'
                  }}
                  formatter={(value, _name, props) => [ 
                    <span className="font-black text-slate-900" key="v">{metric === 'value' ? `${value.toLocaleString()} FCFA` : `${value} Lots`}</span>, 
                    <span className="text-xs font-bold uppercase text-slate-400 tracking-widest" key="n">{props.payload.distributeur}</span> 
                  ]}
                />
              </Treemap>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="premium-card glass p-8 min-h-[500px]">
          <div className="flex items-center justify-between mb-8">
            <div className="space-y-1">
               <h3 className="text-xl font-black text-slate-800 dark:text-white uppercase tracking-tight flex items-center gap-3">
                 <PieIcon className="text-purple-500" size={24} />
                 Efficacité Sectorielle
               </h3>
               <p className="text-xs font-bold text-slate-400">Taux de succès par famille (%)</p>
            </div>
          </div>
          <div className="h-[380px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={successRate}
                  cx="50%"
                  cy="50%"
                  innerRadius={100}
                  outerRadius={140}
                  paddingAngle={8}
                  dataKey="taux_succes"
                  nameKey="famille"
                >
                  {successRate.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} cornerRadius={8} />
                  ))}
                </Pie>
                <Tooltip 
                  contentStyle={{ borderRadius: '16px', border: 'none', boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.1)' }}
                  formatter={(value) => <span className="font-black">{value}%</span>}
                />
                <Legend 
                  layout="horizontal" 
                  align="center" 
                  verticalAlign="bottom"
                  formatter={(value) => <span className="text-[10px] font-black uppercase tracking-tighter text-slate-400">{value}</span>}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* SlideOver for Profiles */}
      <SlideOver 
        isOpen={slideOver.isOpen} 
        onClose={() => setSlideOver({...slideOver, isOpen: false})}
        title={slideOver.title}
        subtitle={slideOver.subtitle}
      >
        <ProfileContent type={slideOver.type} id={slideOver.id} />
      </SlideOver>

      {/* Ingestion Cockpit Modal */}
      {ingestionData && (
        <IngestionViewer 
          data={ingestionData} 
          onSave={handleIngestionSave} 
          onCancel={() => setIngestionData(null)} 
        />
      )}
    </div>
  );
};

const KPICard = ({ title, value, icon, trend, yoyTrend, loading }) => (
  <div className="premium-card glass p-6 group cursor-default relative overflow-hidden bg-white/60 dark:bg-[#0a192f]/60 hover:bg-white dark:hover:bg-[#0f2442] transition-colors">
    <div className="absolute -inset-2 bg-gradient-to-tr from-transparent via-primary-500/5 to-accent-500/5 opacity-0 group-hover:opacity-100 blur-2xl transition-all duration-700 pointer-events-none" />
    <div className="flex items-start justify-between relative z-10">
      <div className="space-y-3">
        <p className="text-[10px] font-black text-slate-400 uppercase tracking-[0.2em]">{title}</p>
        <div className="h-10 flex items-center gap-3">
          {loading ? (
            <div className="h-6 w-32 bg-slate-100 dark:bg-primary-950 animate-pulse rounded-xl" />
          ) : (
            <>
              <h4 className="text-xl font-black text-slate-800 dark:text-white tabular-nums tracking-tighter leading-none">{value}</h4>
              {yoyTrend !== null && yoyTrend !== undefined && (
                <div className={`px-2 py-0.5 rounded-md text-[10px] font-black flex items-center gap-0.5 shadow-sm ${yoyTrend >= 0 ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-500/20 dark:text-emerald-400 border border-emerald-200 dark:border-emerald-500/30' : 'bg-red-100 text-red-700 dark:bg-red-500/20 dark:text-red-400 border border-red-200 dark:border-red-500/30'}`}>
                  {yoyTrend > 0 ? '↑' : (yoyTrend < 0 ? '↓' : '=')} {Math.abs(yoyTrend)}%
                </div>
              )}
            </>
          )}
        </div>
        <div className="flex items-center gap-2">
           <span className="w-2 h-2 rounded-full bg-accent-500 animate-pulse-soft" />
           <p className="text-[10px] font-bold text-slate-400 uppercase tracking-tight">{trend}</p>
        </div>
      </div>
      <div className="p-3 rounded-2xl bg-slate-50 dark:bg-primary-950 border border-slate-100 dark:border-primary-900 shadow-sm group-hover:-translate-y-1 transition-transform duration-300 group-hover:shadow-primary-500/10 group-hover:shadow-lg">
        {icon}
      </div>
    </div>
  </div>
);

export default Dashboard;
