import React, { useState, useEffect } from 'react';
import { Search, Filter, Edit3, Check, X, Info, Download, Database } from 'lucide-react';
import * as api from '../api';
import { useToast } from '../components/Toast';

const MarketExplorer = () => {
  const toast = useToast();
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);
  
  // Search state
  const [searchStructure, setSearchStructure] = useState('');
  const [searchGamme, setSearchGamme] = useState('');
  const [searchDistributeur, setSearchDistributeur] = useState('');
  
  // Edit state
  const [editingId, setEditingId] = useState(null);
  const [editValues, setEditValues] = useState({ montant: '', notes: '', annee_previsionnelle: '', note_terrain: '' });
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const results = await api.fetchMarketData();
      setData(results);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleEditClick = (row) => {
    setEditingId(row.id);
    setEditValues({
      montant: row.montant_machine || '',
      notes: row.notes_estimation || '',
      annee_previsionnelle: row.annee_previsionnelle || '',
      note_terrain: row.note_terrain || ''
    });
  };

  const handleSave = async (id) => {
    setSaving(true);
    try {
      await api.updateSoumission(id, {
        montant_estime_machine: editValues.montant ? parseFloat(editValues.montant) : null,
        notes_estimation: editValues.notes || null,
        annee_previsionnelle: editValues.annee_previsionnelle ? parseInt(editValues.annee_previsionnelle, 10) : null,
        note_terrain: editValues.note_terrain || null
      });
      setEditingId(null);
      toast("Modifications enregistrées", "success");
      loadData();
    } catch (e) {
      console.error(e);
      toast("Erreur lors de la sauvegarde.", "error");
    } finally {
      setSaving(false);
    }
  };

  const filteredData = data.filter(r => {
    const sMatch = r.institution?.toLowerCase().includes(searchStructure.toLowerCase());
    const gMatch = (r.gamme || '').toLowerCase().includes(searchGamme.toLowerCase());
    const dMatch = r.distributeur?.toLowerCase().includes(searchDistributeur.toLowerCase());
    return sMatch && gMatch && dMatch;
  });

  return (
    <div className="space-y-6 animate-in fade-in duration-500 pb-10">
      <div className="flex flex-col md:flex-row justify-between md:items-center gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-800 dark:text-white">Explorateur de Marché</h2>
          <p className="text-slate-500 dark:text-slate-400 mt-1">
            Cartographie brute de l'état actuel. Séparez les prix contrats (Bundle) des prix équipements (Secs).
          </p>
        </div>
        <div className="flex items-center gap-3">
           <button className="px-4 py-2 border border-slate-200 dark:border-slate-800 rounded-xl text-sm font-bold flex items-center gap-2 hover:bg-slate-50 dark:hover:bg-slate-900 transition-all text-slate-600 dark:text-slate-300">
             <Filter size={16} /> Filtres Avancés
           </button>
           <button className="px-4 py-2 bg-slate-900 dark:bg-white text-white dark:text-slate-900 rounded-xl text-sm font-bold shadow-lg hover:-translate-y-0.5 transition-all flex items-center gap-2">
             <Download size={16} /> Exporter vue
           </button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="relative">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input 
            type="text" placeholder="Structure (ex: Fann)..." 
            className="w-full pl-10 pr-4 py-3 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl text-sm shadow-sm focus:ring-2 focus:ring-primary-500 outline-none"
            value={searchStructure} onChange={e => setSearchStructure(e.target.value)}
          />
        </div>
        <div className="relative">
          <Database size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input 
            type="text" placeholder="Gamme métier (ex: Biochimie)..." 
            className="w-full pl-10 pr-4 py-3 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl text-sm shadow-sm focus:ring-2 focus:ring-primary-500 outline-none"
            value={searchGamme} onChange={e => setSearchGamme(e.target.value)}
          />
        </div>
        <div className="relative">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input 
            type="text" placeholder="Distributeur..." 
            className="w-full pl-10 pr-4 py-3 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl text-sm shadow-sm focus:ring-2 focus:ring-primary-500 outline-none"
            value={searchDistributeur} onChange={e => setSearchDistributeur(e.target.value)}
          />
        </div>
      </div>

      <div className="premium-card glass overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 dark:bg-slate-800/50 text-[10px] font-black uppercase text-slate-400 tracking-wider">
                <th className="px-5 py-4">Établissement</th>
                <th className="px-5 py-4">Concurrent & Équipement</th>
                <th className="px-5 py-4 text-emerald-600 dark:text-emerald-500">Montant Global (PV)</th>
                <th className="px-5 py-4 text-primary-600 dark:text-primary-500 border-l border-slate-200 dark:border-slate-800">Prix Machine Estimé <Info size={12} className="inline ml-1 opacity-50"/></th>
                <th className="px-5 py-4 text-orange-500 dark:text-orange-400 border-l border-slate-200 dark:border-slate-800">Intelligence Terrain <Info size={12} className="inline ml-1 opacity-50"/></th>
                <th className="px-5 py-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {loading ? (
                <tr><td colSpan="6" className="px-5 py-10 text-center text-sm font-bold text-slate-400">Scan du marché en cours...</td></tr>
              ) : filteredData.length === 0 ? (
                <tr><td colSpan="6" className="px-5 py-10 text-center text-sm font-bold text-slate-400">Aucun résultat trouvé.</td></tr>
              ) : filteredData.map(row => (
                <tr key={row.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/20 group transition-colors">
                  <td className="px-5 py-4">
                     <p className="text-xs font-bold text-slate-800 dark:text-white">{row.institution}</p>
                     <p className="text-[10px] text-slate-400 font-medium">{row.annee} • {row.ref_ao}</p>
                  </td>
                  <td className="px-5 py-4">
                     <div className="flex flex-col gap-1">
                        <span className="text-[10px] font-black uppercase px-2 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-slate-500 w-fit tracking-wider">
                           {row.distributeur}
                        </span>
                        <p className="text-xs font-bold text-slate-700 dark:text-slate-300">{row.modele || row.gamme || "N/A"}</p>
                     </div>
                  </td>
                  <td className="px-5 py-4">
                     {row.montant_global ? (
                       <p className="text-sm font-black tabular-nums text-slate-700 dark:text-slate-200">{row.montant_global.toLocaleString()}</p>
                     ) : (
                       <span className="text-xs text-slate-400 italic">Non renseigné</span>
                     )}
                     <p className="text-[9px] text-slate-400 uppercase tracking-widest font-black">Marché Brut</p>
                  </td>
                  <td className="px-5 py-4 border-l border-slate-100 dark:border-slate-800 bg-primary-50/30 dark:bg-primary-900/10">
                    {editingId === row.id ? (
                      <div className="flex flex-col gap-2 relative z-10">
                         <input 
                           type="number" 
                           placeholder="Montant FCFA..."
                           className="w-full px-3 py-1.5 text-xs font-bold border border-primary-200 dark:border-primary-800 bg-white dark:bg-slate-900 rounded focus:outline-none focus:ring-1 focus:ring-primary-500"
                           value={editValues.montant}
                           onChange={e => setEditValues({...editValues, montant: e.target.value})}
                         />
                         <input 
                           type="text" 
                           placeholder="Ex: Confirmation Commerciale"
                           className="w-full px-3 py-1.5 text-[10px] border border-primary-200 dark:border-primary-800 bg-white dark:bg-slate-900 rounded focus:outline-none focus:ring-1 focus:ring-primary-500"
                           value={editValues.notes}
                           onChange={e => setEditValues({...editValues, notes: e.target.value})}
                         />
                      </div>
                    ) : (
                      <div>
                         {row.montant_machine ? (
                           <>
                             <p className="text-sm font-black tabular-nums text-primary-600 dark:text-primary-400">{row.montant_machine.toLocaleString()}</p>
                             {row.notes_estimation && (
                                <p className="text-[9px] text-primary-500/70 italic mt-0.5 leading-tight max-w-[150px] truncate" title={row.notes_estimation}>
                                  {row.notes_estimation}
                                </p>
                             )}
                           </>
                         ) : (
                           <p className="text-[10px] text-slate-400 font-bold uppercase tracking-widest opacity-50">Aucune Estimation</p>
                         )}
                      </div>
                    )}
                  </td>
                  <td className="px-5 py-4 border-l border-slate-100 dark:border-slate-800 bg-orange-50/30 dark:bg-orange-900/10">
                    {editingId === row.id ? (
                      <div className="flex flex-col gap-2 relative z-10">
                         <input 
                           type="number" 
                           placeholder="Année forcée (ex: 2026)"
                           className="w-full px-3 py-1.5 text-xs font-bold border border-orange-200 dark:border-orange-800 bg-white dark:bg-slate-900 rounded focus:outline-none focus:ring-1 focus:ring-orange-500"
                           value={editValues.annee_previsionnelle}
                           onChange={e => setEditValues({...editValues, annee_previsionnelle: e.target.value})}
                         />
                         <input 
                           type="text" 
                           placeholder="Notes Terrain..."
                           className="w-full px-3 py-1.5 text-[10px] border border-orange-200 dark:border-orange-800 bg-white dark:bg-slate-900 rounded focus:outline-none focus:ring-1 focus:ring-orange-500"
                           value={editValues.note_terrain}
                           onChange={e => setEditValues({...editValues, note_terrain: e.target.value})}
                         />
                      </div>
                    ) : (
                      <div className="space-y-1">
                         {row.annee_previsionnelle ? (
                           <div className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-black bg-orange-500 text-white tracking-widest shadow-sm">
                             FORCÉ : {row.annee_previsionnelle}
                           </div>
                         ) : (
                            <p className="text-[10px] text-slate-400 font-bold uppercase tracking-widest opacity-50">Cycle Auto (IA)</p>
                         )}
                         {row.note_terrain && (
                            <p className="text-[9px] text-orange-600/70 dark:text-orange-400 italic leading-tight max-w-[150px] truncate" title={row.note_terrain}>
                              « {row.note_terrain} »
                            </p>
                         )}
                      </div>
                    )}
                  </td>
                  <td className="px-5 py-4 text-right">
                     {editingId === row.id ? (
                        <div className="flex items-center justify-end gap-2">
                           <button onClick={() => setEditingId(null)} className="p-1.5 rounded-lg bg-slate-100 text-slate-500 hover:bg-slate-200"><X size={14} /></button>
                           <button onClick={() => handleSave(row.id)} disabled={saving} className="p-1.5 rounded-lg bg-emerald-500 text-white hover:bg-emerald-600"><Check size={14} /></button>
                        </div>
                     ) : (
                        <button 
                           onClick={() => handleEditClick(row)}
                           className="p-2 rounded-xl border border-transparent hover:border-primary-200 dark:hover:border-primary-800 text-primary-500/50 hover:text-primary-600 hover:bg-primary-50/50 dark:hover:bg-primary-900/20 transition-all"
                           title="Renseigner Prix Machine"
                        >
                           <Edit3 size={16} />
                        </button>
                     )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default MarketExplorer;
