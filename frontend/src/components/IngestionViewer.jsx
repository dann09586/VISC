import React, { useState } from 'react';
import { 
  CheckCircle, AlertCircle, Save, X, 
  Layers, Package, Factory, TrendingUp 
} from 'lucide-react';

const BU_OPTIONS = ["BIOMED", "IMAGERIE", "CHIRURGIE"];
const FAMILLE_OPTIONS = ["EQUIPEMENT", "REAGENT", "CONSUMABLE"];
const GAMME_BY_BU = {
  "BIOMED": ["BIOCHIMIE", "HEMATOLOGIE", "IMMUNOLOGIE", "HEMOSTASE", "MICROBIOLOGIE", "ELECTROPHORESE"],
  "IMAGERIE": ["SCANNER", "IRM", "ECHOGRAPHIE", "RADIO MOBILE", "MAMMOGRAPHIE", "DENTAIRE"],
  "CHIRURGIE": ["BLOC OPERATOIRE", "INSTRUMENTATION", "CONSOMMABLES BLOC", "MOBILIER MEDICAL"]
};

const IngestionViewer = ({ data, onSave, onCancel }) => {
  const [lines, setLines] = useState(data.lines || []);
  const [isSaving, setIsSaving] = useState(false);

  const updateLine = (id, field, value) => {
    setLines(prev => prev.map(line => {
      if (line.row_id === id) {
        const newLine = { ...line, [field]: value };
        // Reset gamme if BU changes and wasn't compatible
        if (field === 'bu' && !GAMME_BY_BU[value]?.includes(line.gamme)) {
          newLine.gamme = "";
        }
        return newLine;
      }
      return line;
    }));
  };

  const handleFinalSave = async () => {
    setIsSaving(true);
    try {
      // Map back to backend structure
      const formattedData = lines.map(l => ({
        STRUCTURE: data.structure_detected,
        ANNEE: data.year_detected,
        DESCRIPTION: l.description,
        DISTRIBUTEURS: l.distributeur,
        MONTANT_NUMERIQUE: l.montant,
        STATUT_ATTRIBUTION: l.attribution,
        BU: l.bu,
        GAMME: l.gamme,
        FAMILLE: l.famille
      }));
      await onSave(formattedData);
    } finally {
      setIsSaving(false);
    }
  };

  const uncertainCount = lines.filter(l => !l.gamme || l.is_uncertain).length;

  return (
    <div className="fixed inset-0 z-[100] bg-slate-900/40 backdrop-blur-md flex items-center justify-center p-6 animate-in fade-in duration-300">
      <div className="bg-white dark:bg-slate-900 w-full max-w-7xl h-[90vh] rounded-[2.5rem] shadow-2xl flex flex-col overflow-hidden border border-white/20">
        
        {/* Header */}
        <div className="p-8 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between bg-slate-50/50 dark:bg-slate-800/50">
          <div>
            <h2 className="text-xl font-black text-slate-800 dark:text-white uppercase tracking-tight flex items-center gap-3">
              <Layers className="text-primary-500" />
              Cockpit d'Ingestion : {data.structure_detected} ({data.year_detected})
            </h2>
            <p className="text-sm font-bold text-slate-400 mt-1 uppercase tracking-widest">
              {uncertainCount > 0 ? (
                <span className="text-orange-500 flex items-center gap-1">
                  <AlertCircle size={14} /> {uncertainCount} lignes nécessitent un mapping manuel
                </span>
              ) : (
                <span className="text-emerald-500 flex items-center gap-1">
                  <CheckCircle size={14} /> Toutes les lignes sont prêtes pour l'injection
                </span>
              )}
            </p>
          </div>
          <div className="flex items-center gap-3">
            <button 
              onClick={onCancel}
              className="px-6 py-3 rounded-2xl text-xs font-black uppercase tracking-widest bg-slate-100 dark:bg-slate-800 text-slate-500 hover:bg-slate-200 transition-colors"
            >
              Annuler
            </button>
            <button 
              onClick={handleFinalSave}
              disabled={isSaving}
              className="px-8 py-3 rounded-2xl text-xs font-black uppercase tracking-widest bg-primary-500 text-white shadow-lg shadow-primary-500/20 hover:scale-105 active:scale-95 transition-all flex items-center gap-2"
            >
              <Save size={16} />
              {isSaving ? "Injection..." : "Valider & Enregistrer"}
            </button>
          </div>
        </div>

        {/* Content Table */}
        <div className="flex-1 overflow-auto p-4">
          <table className="w-full border-separate border-spacing-y-2">
            <thead className="sticky top-0 bg-white dark:bg-slate-900 z-10">
              <tr>
                <th className="px-4 py-3 text-[10px] font-black text-slate-400 uppercase tracking-widest">Description PV</th>
                <th className="px-4 py-3 text-[10px] font-black text-slate-400 uppercase tracking-widest">BU</th>
                <th className="px-4 py-3 text-[10px] font-black text-slate-400 uppercase tracking-widest">Famille (CapEx/OpEx)</th>
                <th className="px-4 py-3 text-[10px] font-black text-slate-400 uppercase tracking-widest">Gamme</th>
                <th className="px-4 py-3 text-[10px] font-black text-slate-400 uppercase tracking-widest text-right">Montant</th>
              </tr>
            </thead>
            <tbody>
              {lines.map(line => (
                <tr key={line.row_id} className="group animate-in slide-in-from-bottom-2 duration-300">
                  <td className="px-4 py-4 bg-slate-50/50 dark:bg-slate-800/30 rounded-l-2xl border-y border-l border-slate-100 dark:border-slate-800">
                    <p className="text-[11px] font-bold text-slate-800 dark:text-slate-200 uppercase leading-tight line-clamp-2 max-w-xs">{line.description}</p>
                    <p className="text-[9px] font-black text-slate-400 uppercase mt-1 tracking-tighter">{line.distributeur}</p>
                  </td>
                  
                  {/* BU Selector */}
                  <td className="px-4 py-4 bg-slate-50/50 dark:bg-slate-800/30 border-y border-slate-100 dark:border-slate-800">
                    <select 
                      value={line.bu || ""} 
                      onChange={(e) => updateLine(line.row_id, 'bu', e.target.value)}
                      className="w-full bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2 text-[10px] font-black uppercase transition-all focus:border-primary-500 outline-none"
                    >
                      <option value="">Sélection BU</option>
                      {BU_OPTIONS.map(opt => <option key={opt} value={opt}>{opt}</option>)}
                    </select>
                  </td>

                  {/* Famille Selector */}
                  <td className="px-4 py-4 bg-slate-50/50 dark:bg-slate-800/30 border-y border-slate-100 dark:border-slate-800">
                    <select 
                      value={line.famille || ""} 
                      onChange={(e) => updateLine(line.row_id, 'famille', e.target.value)}
                      className="w-full bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2 text-[10px] font-black uppercase transition-all focus:border-primary-500 outline-none"
                    >
                      {FAMILLE_OPTIONS.map(opt => <option key={opt} value={opt}>{opt}</option>)}
                    </select>
                  </td>

                  {/* Gamme Selector */}
                  <td className="px-4 py-4 bg-slate-50/50 dark:bg-slate-800/30 border-y border-slate-100 dark:border-slate-800">
                    <select 
                      value={line.gamme || ""} 
                      onChange={(e) => updateLine(line.row_id, 'gamme', e.target.value)}
                      className={`w-full bg-white dark:bg-slate-900 border rounded-xl px-3 py-2 text-[10px] font-black uppercase transition-all focus:border-primary-500 outline-none ${!line.gamme ? 'border-orange-200 bg-orange-50/50' : 'border-slate-200 dark:border-slate-700'}`}
                    >
                      <option value="">Sélection Gamme</option>
                      {(GAMME_BY_BU[line.bu] || []).map(opt => <option key={opt} value={opt}>{opt}</option>)}
                    </select>
                  </td>

                  <td className="px-4 py-4 bg-slate-50/50 dark:bg-slate-800/30 rounded-r-2xl border-y border-r border-slate-100 dark:border-slate-800 text-right">
                    <p className="text-[11px] font-black text-slate-800 dark:text-white tabular-nums">{(line.montant || 0).toLocaleString()} FCFA</p>
                    <p className="text-[8px] font-black text-emerald-500 uppercase mt-0.5">{line.attribution}</p>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Legend / Tip */}
        <div className="p-6 bg-slate-50/30 dark:bg-slate-800/30 border-t border-slate-100 dark:border-slate-800">
          <div className="flex items-center gap-6 text-[9px] font-black text-slate-400 uppercase tracking-widest">
            <div className="flex items-center gap-2">
              <div className="w-1.5 h-1.5 rounded-full bg-orange-400" />
              Champs à mapper manuellement
            </div>
            <div className="flex items-center gap-2">
              <div className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
              Saisie intelligente effectuée
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default IngestionViewer;
