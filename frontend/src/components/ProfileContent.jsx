import React, { useState, useEffect } from 'react';
import { 
  TrendingUp, Award, Calendar, FileText, Download, 
  MapPin, Clock, Shield, Sword, AlertTriangle, Edit3, Check, X, MessageSquare 
} from 'lucide-react';
import * as api from '../api';

const ProfileContent = ({ type, id }) => {
  const [profile, setProfile] = useState(null);
  const [opportunities, setOpportunities] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const loadProfile = async () => {
      setLoading(true);
      try {
        let data;
        if (type === 'distributor') {
          data = await api.fetchDistributorProfile(id);
        } else {
          data = await api.fetchInstitutionProfile(id);
          // Load hunting calendar and filter for this institution
          const allOpps = await api.fetchHuntingCalendar();
          setOpportunities(allOpps.filter(o => o.institution_id === parseInt(id)));
        }
        setProfile(data);
      } catch (e) {
        console.error("Error loading profile:", e);
      } finally {
        setLoading(false);
      }
    };
    loadProfile();
  }, [type, id]);

  const [editingOpp, setEditingOpp] = useState(null);
  const [editFields, setEditFields] = useState({ annee: '', note: '' });

  const handleEditOpp = (opp) => {
    setEditingOpp(opp.id);
    setEditFields({ 
      annee: opp.annee_renouvellement, 
      note: opp.note_terrain || '' 
    });
  };

  const handleSaveOpp = async (oppId) => {
    try {
      await api.updateSoumission(oppId, {
        annee_previsionnelle: parseInt(editFields.annee),
        note_terrain: editFields.note
      });
      setEditingOpp(null);
      // Refresh
      const allOpps = await api.fetchHuntingCalendar();
      setOpportunities(allOpps.filter(o => o.institution_id === parseInt(id)));
    } catch (err) {
      console.error(err);
    }
  };

  if (loading) return (
    <div className="flex flex-col items-center justify-center h-64 space-y-4">
      <div className="w-12 h-12 border-4 border-primary-500 border-t-transparent rounded-full animate-spin" />
      <p className="text-sm font-bold text-slate-400 uppercase tracking-widest">Analyse 360° en cours...</p>
    </div>
  );

  if (!profile) return <div className="text-slate-400 text-center py-20">Profil non trouvé</div>;

  return (
    <div className="space-y-10 animate-in slide-in-from-right duration-500">
      {/* Header Info */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <StatItem 
          label="Impact Global" 
          value={`${(profile.ca_total || 0).toLocaleString()} FCFA`} 
          icon={<TrendingUp size={18} className="text-emerald-500" />}
        />
        <StatItem 
          label="Performance" 
          value={type === 'distributor' ? `${profile.taux_succes || 0}% Victoires` : `${profile.history?.length || 0} Dossiers`} 
          icon={<Award size={18} className="text-primary-500" />}
        />
      </div>

      {/* PREDICTIVE SECTION (For Institutions) */}
      {type === 'institution' && opportunities.length > 0 && (
        <section className="space-y-6 animate-in fade-in zoom-in duration-500">
          <div className="flex items-center gap-3">
             <div className="w-8 h-8 rounded-xl bg-orange-500/10 flex items-center justify-center text-orange-500">
                <AlertTriangle size={18} />
             </div>
             <h4 className="text-sm font-black text-slate-800 dark:text-white uppercase tracking-tight">Opportunités de Renouvellement</h4>
          </div>
          <div className="space-y-3">
             {opportunities.map(opp => (
                <div key={opp.id} className={`group p-4 rounded-2xl border-2 flex items-center justify-between transition-all hover:scale-[1.02] ${opp.posture === 'CONQUETE' ? 'border-red-100 bg-red-50/20' : 'border-emerald-100 bg-emerald-50/20'}`}>
                    <div className="flex items-center gap-4 flex-1">
                       <div className={`p-2 rounded-xl bg-white shadow-sm ${opp.posture === 'CONQUETE' ? 'text-red-500' : 'text-emerald-500'}`}>
                          {opp.posture === 'CONQUETE' ? <Sword size={16} /> : <Shield size={16} />}
                       </div>
                       <div className="flex-1">
                          <p className="text-xs font-black text-slate-800 dark:text-white uppercase tracking-tight">{opp.produit_nom}</p>
                          <p className="text-[10px] font-bold text-slate-400">Détenteur : {opp.distributeur_actuel}</p>
                          {opp.note_terrain && (
                            <div className="mt-1 flex items-center gap-1.5 text-[9px] font-bold text-primary-500 bg-primary-50 dark:bg-primary-900/20 px-2 py-0.5 rounded-md w-fit ring-1 ring-primary-100 dark:ring-primary-900/30">
                               <MessageSquare size={10} />
                               {opp.note_terrain}
                            </div>
                          )}
                       </div>
                    </div>

                    {editingOpp === opp.id ? (
                      <div className="flex items-center gap-2 animate-in fade-in zoom-in duration-200">
                         <input 
                           type="number" 
                           className="w-16 px-2 py-1 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg text-[10px] font-black focus:ring-2 focus:ring-primary-500 outline-none"
                           value={editFields.annee}
                           onChange={(e) => setEditFields({...editFields, annee: e.target.value})}
                         />
                         <input 
                           type="text" 
                           placeholder="Note terrain..."
                           className="w-32 px-2 py-1 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg text-[10px] font-bold focus:ring-2 focus:ring-primary-500 outline-none"
                           value={editFields.note}
                           onChange={(e) => setEditFields({...editFields, note: e.target.value})}
                         />
                         <button onClick={() => handleSaveOpp(opp.id)} className="p-1.5 bg-emerald-500 text-white rounded-lg hover:scale-110 active:scale-95 transition-all"><Check size={14}/></button>
                         <button onClick={() => setEditingOpp(null)} className="p-1.5 bg-slate-100 dark:bg-slate-800 text-slate-400 rounded-lg hover:scale-110 active:scale-95 transition-all"><X size={14}/></button>
                      </div>
                    ) : (
                      <div className="flex items-center gap-4">
                        <div className="text-right">
                           <p className={`text-xs font-black ${opp.urgency === 'HIGH' ? 'text-orange-500' : 'text-slate-400'}`}>{opp.annee_renouvellement}</p>
                           <p className="text-[8px] font-black uppercase tracking-widest text-slate-300">Échéance</p>
                        </div>
                        <button 
                          onClick={() => handleEditOpp(opp)}
                          className="p-2 rounded-xl bg-white dark:bg-slate-900 border border-slate-100 dark:border-slate-800 text-slate-400 hover:text-primary-500 hover:border-primary-500/20 transition-all opacity-0 group-hover:opacity-100 shadow-sm"
                        >
                           <Edit3 size={14} />
                        </button>
                      </div>
                    )}
                 </div>
              ))}
          </div>
        </section>
      )}

      {/* Tables & History */}
      <section className="space-y-6">
         <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-xl bg-primary-500/10 flex items-center justify-center text-primary-500">
               <Clock size={18} />
            </div>
            <h4 className="text-sm font-black text-slate-800 dark:text-white uppercase tracking-tight">Historique d'Activité</h4>
         </div>
         <div className="overflow-hidden rounded-3xl border border-slate-100 dark:border-slate-800 bg-white/50 dark:bg-slate-900/50 shadow-sm">
            <table className="w-full text-left border-collapse">
               <thead>
                  <tr className="bg-slate-50 dark:bg-slate-800">
                     <th className="px-4 py-3 text-[10px] font-black uppercase text-slate-400 tracking-widest">Détails</th>
                     <th className="px-4 py-3 text-[10px] font-black uppercase text-slate-400 tracking-widest">Montant</th>
                     <th className="px-4 py-3 text-[10px] font-black uppercase text-slate-400 tracking-widest">Statut</th>
                  </tr>
               </thead>
               <tbody className="divide-y divide-slate-50 dark:divide-slate-800">
                  {profile.history && profile.history.map((item, i) => (
                     <tr key={item.id || i} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/50 transition-colors">
                        <td className="px-4 py-4">
                           <p className="text-[10px] font-bold text-slate-700 dark:text-slate-200 truncate max-w-[180px]">{item.produit || item.institution || item.distributeur}</p>
                           <p className="text-[8px] font-black text-slate-400 uppercase tracking-[0.1em] mt-0.5">{item.annee} • {item.ref_ao}</p>
                        </td>
                        <td className="px-4 py-4 text-[10px] font-black text-slate-900 dark:text-white tabular-nums">{(item.montant || 0).toLocaleString()}</td>
                        <td className="px-4 py-4">
                           <span className={`px-2 py-0.5 rounded-full text-[8px] font-black uppercase tracking-tighter ${item.attribution?.includes('Attribué') ? 'bg-emerald-500/10 text-emerald-600' : 'bg-slate-100 dark:bg-slate-800 text-slate-400'}`}>
                              {item.attribution || 'En cours'}
                           </span>
                        </td>
                     </tr>
                  ))}
               </tbody>
            </table>
         </div>
      </section>

      {/* Actions (PDF) */}
      {type === 'institution' && (
        <div className="pt-6 border-t border-slate-100 dark:border-slate-800">
           <button 
             onClick={() => api.downloadBriefReport(id, profile.nom || 'Etablissement')}
             className="w-full py-4 bg-slate-900 dark:bg-white text-white dark:text-slate-900 rounded-2xl text-xs font-black uppercase tracking-[0.15em] flex items-center justify-center gap-3 hover:shadow-2xl hover:-translate-y-0.5 active:scale-95 transition-all"
           >
              <Download size={18} />
              Générer Brief de Compte PDF
           </button>
           <p className="text-[9px] text-center text-slate-400 mt-4 font-bold uppercase tracking-widest leading-loose">
             Inclusion automatique des opportunités <br /> prédictives 2025/2027
           </p>
        </div>
      )}
    </div>
  );
};

const StatItem = ({ label, value, icon }) => (
  <div className="p-4 rounded-3xl bg-slate-50 dark:bg-slate-900/50 border border-slate-100 dark:border-slate-800 flex items-center gap-4 transition-all hover:border-primary-500/20">
    <div className="p-3 rounded-2xl bg-white dark:bg-slate-800 shadow-sm">
       {icon}
    </div>
    <div>
       <p className="text-[10px] font-black text-slate-400 uppercase tracking-widest">{label}</p>
       <p className="text-xs font-black text-slate-800 dark:text-white tabular-nums tracking-tight">{value}</p>
    </div>
  </div>
);

export default ProfileContent;
