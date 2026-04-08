import React, { useState, useEffect } from 'react';
import { Database, Search, Filter, ArrowRight, Download, Calendar, Edit2, Check, X, AlertCircle } from 'lucide-react';
import * as api from '../api';
import { useToast } from '../components/Toast';

const TenderListPage = () => {
  const toast = useToast();
  const [tenders, setTenders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [editingId, setEditingId] = useState(null);
  const [editValues, setEditValues] = useState({});
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    loadTenders();
  }, []);

  const loadTenders = async () => {
    setLoading(true);
    try {
      const data = await api.fetchTenders();
      setTenders(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleEditClick = (tender) => {
    // For MVP, we edit the first soumission related to this tender (assuming 1 per line in the original file)
    // In a more complex view, we'd list soumissions per tender.
    // For now, let's look for the first soumission.
    fetchSoumissions(tender.id);
  };

  const fetchSoumissions = async (tenderId) => {
    try {
      const soumissions = await api.fetchSoumissionsByTender(tenderId);
      if (soumissions.length > 0) {
        const s = soumissions[0];
        setEditingId(s.id);
        setEditValues({
          montant: s.montant || 0,
          attribution: s.attribution
        });
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      await api.updateSoumission(editingId, editValues);
      setEditingId(null);
      toast("Attribution mise à jour", "success");
      loadTenders(); // Refresh
    } catch (e) {
      console.error(e);
      toast("Erreur lors de la mise à jour", "error");
    } finally {
      setSaving(false);
    }
  };

  const filteredTenders = tenders.filter(t => {
    const term = searchTerm.toLowerCase();
    return (
      (t.ref_ao || '').toLowerCase().includes(term) ||
      (t.institution_nom || '').toLowerCase().includes(term)
    );
  });

  return (
    <div className="space-y-6 animate-in fade-in duration-500">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-800 dark:text-white">Registre des Appels d'Offres</h2>
          <p className="text-slate-500 dark:text-slate-400 mt-1">
            Recherchez et modifiez les statuts de vos marchés en temps réel.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button className="flex items-center gap-2 px-4 py-2 rounded-xl bg-primary-600 text-white hover:bg-primary-700 transition-all text-sm font-medium shadow-lg shadow-primary-500/20">
            <Download size={16} />
            Exporter CSV
          </button>
        </div>
      </div>

      <div className="premium-card glass min-h-[500px]">
        <div className="p-4 border-b border-slate-200 dark:border-slate-800 flex items-center gap-4">
          <div className="relative flex-1">
            <Search size={18} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <input 
              type="text" 
              placeholder="Rechercher un Modèle ou une Référence (ex: Humalyte Plus)..." 
              className="w-full bg-slate-50 dark:bg-slate-950/50 border border-slate-200 dark:border-slate-800 rounded-xl pl-10 pr-4 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500/20"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left">
            <thead>
              <tr className="text-slate-500 text-xs font-bold uppercase tracking-wider">
                <th className="px-6 py-4">Référence / Modèle</th>
                <th className="px-6 py-4">Année</th>
                <th className="px-6 py-4">Statut / Montant</th>
                <th className="px-6 py-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {loading ? (
                <tr>
                  <td colSpan="4" className="px-6 py-10 text-center text-slate-400">Chargement...</td>
                </tr>
              ) : filteredTenders.length === 0 ? (
                <tr>
                  <td colSpan="4" className="px-6 py-10 text-center text-slate-400 text-sm">
                    Aucun résultat correspondant à votre recherche.
                  </td>
                </tr>
              ) : filteredTenders.map((tender) => (
                <tr key={tender.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/20 transition-all group">
                  <td className="px-6 py-4">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-xl bg-primary-50 dark:bg-primary-900/10 text-primary-600 dark:text-primary-400 flex items-center justify-center font-bold text-xs ring-1 ring-primary-100 dark:ring-primary-900/30">
                        AO
                      </div>
                      <div>
                        <span className="font-bold text-slate-700 dark:text-slate-200 block">{tender.ref_ao}</span>
                        <span className="text-xs text-slate-400 font-medium">Hôpital ID: {tender.institution_id}</span>
                      </div>
                    </div>
                  </td>
                  <td className="px-6 py-4 text-slate-500 dark:text-slate-400 text-sm font-bold">
                    {tender.annee}
                  </td>
                  <td className="px-6 py-4">
                    <div className="flex flex-col gap-1">
                      {tender.nb_soumissions > 0 ? (
                        <span className={`text-[10px] font-black uppercase px-2 py-0.5 rounded-md w-fit ${
                          tender.nb_attribues > 0 ? 'bg-emerald-100 text-emerald-700' : 'bg-slate-100 text-slate-500'
                        }`}>
                          {tender.nb_attribues > 0 ? `${tender.nb_attribues} Attribué(s)` : 'En attente / Inconnu'}
                        </span>
                      ) : (
                        <span className="text-[10px] font-black uppercase px-2 py-0.5 rounded-md w-fit bg-red-100 text-red-700">
                          Vide
                        </span>
                      )}
                      <span className="text-[10px] font-bold text-slate-400 tabular-nums">{tender.nb_soumissions} soumission(s) liées</span>
                    </div>
                  </td>
                  <td className="px-6 py-4 text-right">
                    <button 
                      onClick={() => handleEditClick(tender)}
                      className="p-2.5 rounded-xl hover:bg-primary-50 dark:hover:bg-primary-500/10 text-slate-400 hover:text-primary-600 transition-all"
                    >
                      <Edit2 size={16} />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Quick Edit Modal (Simplified for Sprint 1) */}
      {editingId && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 backdrop-blur-sm animate-in fade-in duration-300 p-4">
          <div className="bg-white dark:bg-slate-900 w-full max-w-md rounded-3xl shadow-2xl p-8 border border-slate-100 dark:border-slate-800 space-y-6">
            <div className="flex items-center justify-between">
              <h3 className="text-xl font-black text-slate-800 dark:text-white">Édition Commerciale</h3>
              <button onClick={() => setEditingId(null)} className="p-2 text-slate-400 hover:text-slate-600">
                <X size={20} />
              </button>
            </div>
            
            <div className="space-y-4">
              <div>
                <label className="block text-xs font-black text-slate-400 uppercase tracking-widest mb-2">Statut d'Attribution</label>
                <select 
                  className="w-full bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 rounded-2xl px-4 py-3 text-sm font-bold focus:ring-2 focus:ring-primary-500/20 outline-none"
                  value={editValues.attribution}
                  onChange={(e) => setEditValues({...editValues, attribution: e.target.value})}
                >
                  <option value="Inconnu">Inconnu (En attente)</option>
                  <option value="Attribué">Attribué (Gagné)</option>
                  <option value="Perdu">Perdu</option>
                  <option value="Annulé">Annulé</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-black text-slate-400 uppercase tracking-widest mb-2">Montant (FCFA)</label>
                <input 
                  type="number"
                  className="w-full bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 rounded-2xl px-4 py-3 text-sm font-bold focus:ring-2 focus:ring-primary-500/20 outline-none"
                  value={editValues.montant}
                  onChange={(e) => setEditValues({...editValues, montant: e.target.value})}
                />
              </div>
            </div>

            <div className="flex gap-3 pt-2">
              <button 
                onClick={handleSave}
                disabled={saving}
                className="flex-1 btn-primary py-3 rounded-2xl font-bold flex items-center justify-center gap-2"
              >
                {saving ? 'Enregistrement...' : <> <Check size={18} /> Valider </>}
              </button>
              <button onClick={() => setEditingId(null)} className="flex-1 bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 py-3 rounded-2xl font-bold hover:bg-slate-200 transition-all">
                Annuler
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default TenderListPage;
